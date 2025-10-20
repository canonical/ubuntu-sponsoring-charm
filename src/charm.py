#!/usr/bin/env python3
# Copyright 2025 Canonical
# See LICENSE file for licensing details.

"""Charm the application."""

import logging
from pathlib import Path
from shutil import copyfile, chown
from subprocess import run, CalledProcessError
from typing import Optional

import ops

import charms.operator_libs_linux.v0.apt as apt
from charms.operator_libs_linux.v1.systemd import (
    service_start,
    service_restart,
    service_disable,
    service_enable)
from charms.traefik_k8s.v2.ingress import (
    IngressPerAppRequirer,
    IngressPerAppReadyEvent,
    IngressPerAppRevokedEvent)
from sponsoring_config import UbuntuSponsoringConfig

logger = logging.getLogger(__name__)

CHARM_PARENT = Path(__file__).parent.parent

HAPPY_MESSAGE = ops.ActiveStatus("ubuntu-sponsoring happily running.")

class UbuntuSponsoringCharmCharm(ops.CharmBase):
    """Charm the application."""

    def __init__(self, framework: ops.Framework):
        super().__init__(framework)
        self.framework.observe(self.on.install, self._on_install)
        self.framework.observe(self.on.start, self._on_start)
        self.framework.observe(self.on.config_changed, self._on_config_changed)
        self.framework.observe(self.on.secret_changed, self._on_secret_changed)
        self._sponsoring_config = UbuntuSponsoringConfig()
        self.ingress = IngressPerAppRequirer(
            self, port=self._sponsoring_config.port, strip_prefix=True, relation_name="ingress")
        self.framework.observe(
            self.ingress.on.ready, self._on_ingress_ready)
        self.framework.observe(
            self.ingress.on.revoked, self._on_ingress_revoked)

    # handlers
    def _on_install(self, event: ops.InstallEvent):
        """Handle installation."""
        self.unit.status = ops.MaintenanceStatus("Installing ubuntu-sponsoring PPA and package")
        # ensure base requirements are satisfied
        logger.info(
            "Installing base requirements = %s", *self._sponsoring_config.base_system_requirements)
        repos = apt.RepositoryMapping()
        apt.update()
        apt.add_package(list(self._sponsoring_config.base_system_requirements))
        # setup and install ubuntu-sponsoring
        logger.info("setting up PPA and installing ubuntu-sponsoring")
        self._ppa_setup(repos)
        # disable the timer after install
        service_disable("ubuntu-sponsoring.timer")
        # setup and install runtime requirements
        apt.add_package(list(self._sponsoring_config.runtime_dependencies))
        # setup local credentials needed for operation
        self._retrieve_and_write_creds(save_path=self._sponsoring_config.creds_path)
        self._write_initial_apache_conf()

    def _on_start(self, event: ops.StartEvent):
        """Handle start event."""
        self.__on_start()

    def __on_start(self):
        if not self._check_creds():
            self.unit.status = ops.ActiveStatus(
                "Credentials not installed. Not attempting service starts")
            return

        service_enable("ubuntu-sponsoring.timer")
        try:
            service_start("ubuntu-sponsoring.service")
        except Exception:
            logger.error("failed to run ubuntu-sponsoring. Check logs")
            self.unit.status = ops.ActiveStatus(
                "unable to run ubuntu-sponsoring. Check logs."
            )
            return
        service_restart("apache2.service")
        self.unit.status = HAPPY_MESSAGE

    def _on_config_changed(self, event: ops.ConfigChangedEvent):
        """Handle Config Change."""
        # first we have to know which config changed, to do the right thing
        # config is lazy-loaded, so there's no "load it all and sort it out"
        # so anything we consider a valid possible config change needs to be documented.
        self.unit.status = ops.MaintenanceStatus("Setting up changed configuration")
        possible_config = {
            key: self.config.get(key) for key in self._sponsoring_config.valid_config_keys}
        if possible_config.get("lp-secret-id", None):
            self._retrieve_and_write_creds(self._sponsoring_config.creds_path)
        # TODO -- deal with changing branches of ubuntu-sponsoring and re-configure
        self.unit.status = HAPPY_MESSAGE

    def _on_secret_changed(self, event: ops.SecretChangedEvent):
        """Handle secret change."""
        self.unit.status = ops.MaintenanceStatus("Creds updated, writing to configured location.")
        self._retrieve_and_write_creds(self._sponsoring_config.creds_path)
        self.unit.status = HAPPY_MESSAGE

    def _on_ingress_ready(self, event: IngressPerAppReadyEvent):
        logger.info("This app's ingress URL: %s", event.url)

    def _on_ingress_revoked(self, event: IngressPerAppRevokedEvent):
        logger.info("This app no longer has ingress")

    def _write_initial_apache_conf(self):
        # copy apache configurations
        # these are normally owned by root
        copyfile(CHARM_PARENT.joinpath(
            self._sponsoring_config.apache_vhost["source"]),
            self._sponsoring_config.apache_vhost["destination"])
        copyfile(CHARM_PARENT.joinpath(
            self._sponsoring_config.apache_directory["source"]),
            self._sponsoring_config.apache_directory["destination"])
        self._sponsoring_config.apache_vhost['link'].symlink_to(
            self._sponsoring_config.apache_vhost['destination']
        )
        self._sponsoring_config.apache_directory['link'].symlink_to(
            self._sponsoring_config.apache_directory['destination']
        )
        # ensure Apache is listening on port configured port
        with self._sponsoring_config.apache_ports_conf.open(mode="a") as fopen:
            fopen.write(f"Listen {self._sponsoring_config.port}")

    # helpers
    def _retrieve_and_write_creds(self, save_path:str):
        """Retrieve credentials from a juju secret and write to save_path."""
        self.unit.status = ops.MaintenanceStatus("retrieving and writing LP Credentials")
        try:
            secret_id = self.config["lp-secret-id"]
        except KeyError:
            logger.error("No 'lp-secret-id' config found, cannot configure LP communication")
            self.unit.status = ops.ActiveStatus(
                "No 'lp-secret-id' config found, cannot configure LP communication")
            return
        try:
            lp_secret = self.model.get_secret(id=secret_id)
        except Exception as e:
            logger.error("Failed to retrieve secret.")
            logger.error(e)
            self.unit.status = ops.ActiveStatus(
                "Failure to retrieve secret"
            )
            return
        try:
            # secrets are saved as key:value.
            # get_content of a secret:${PATH}#file are saved literallly as "key": ${FILE_CONTENTS}
            lp_secret_content = lp_secret.get_content()['lp-creds']
        except Exception as e:
            logger.error("Failed to get secret content.")
            logger.error(e)
            self.unit.status = ops.ActiveStatus(
                "Failed to get secret content."
            )
            return
        # 20251015 -- there's a bug in ubuntu-sponsoring deb package
        # where /var/lib/ubuntu-sponsoring is not being made.
        # until that's merged and the package made, make sure the directory exists
        try:
            cred_dir = Path(self._sponsoring_config.creds_path).parent
            if not cred_dir.exists():
                cred_dir.mkdir(mode=0o774, parents=True, exist_ok=True)
                chown(cred_dir, user="ubuntu-sponsoring", group="ubuntu-sponsoring")
        except Exception:
            logger.error("failed to check and possibly create sponsoring config parent directories.")
        try:
            with open(save_path, "w") as fopen:
                fopen.write(lp_secret_content)
        except Exception as e:
            logger.error("Unable to write file to %s", save_path)
            logger.error(e)
            self.unit.status = ops.ActiveStatus(
                "Unable to write file to {}".format(save_path)
            )
            return
        try:
            chown(save_path, user="ubuntu-sponsoring", group="ubuntu-sponsoring")
        except Exception as e:
            logger.error("Failure change owernship of credentials")
            logger.error(e)
            self.unit.status = ops.ActiveStatus(
                "Failure to change ownership of credentials"
            )
            return

    def _ppa_setup(self, repos: Optional[apt.RepositoryMapping]=None):
        """Setup ubuntu-sponsoring PPA."""
        self.unit.status = ops.MaintenanceStatus("Setting up ubuntu-sponsoring PPA and installing.")
        if not repos:
            repos = apt.RepositoryMapping()
        try:
            apt_repo = self._sponsoring_config.ppa_mapping[self.config['branch']]
        except KeyError:
            self.unit.status = ops.ActiveStatus(
                f"Unsupported branch provided. Must be one of {self.ppa_mapping.keys()}")
        ppa = apt.DebianRepository(
            enabled=True,
            repotype="deb",
            uri=apt_repo,
            release=self._sponsoring_config.valid_release,
            groups=["main",],
            filename="ubuntu-sponsoring-ppa{}.list".format(self.config.get("branch", ""))
        )
        repos.add(ppa)
        # ppa gpg key things are not fully implemented in apt.py
        # working around for the moment
        curl_cmd = [
            "curl", "-o",
            "/etc/apt/trusted.gpg.d/ubuntu-sponsoring-ppa.key.asc",
            "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x{}".format(
                self._sponsoring_config.ppa_gpg_id
            )]
        try:
            run(curl_cmd, check=True)
        except CalledProcessError:
            logger.error("Failed to setup PPA signing key")
            self.unit.status = ops.BlockedStatus(
                "Failed to setup PPA signing key. Required for ubuntu-sponsoring installation"
            )
        apt.update()
        apt.add_package(list(self._sponsoring_config.primary_dependencies))

    def _check_creds(self):
        """Ensure creds are in place."""
        return Path(self._sponsoring_config.creds_path).exists()


if __name__ == "__main__":  # pragma: nocover
    ops.main(UbuntuSponsoringCharmCharm)
