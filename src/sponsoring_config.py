from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class UbuntuSponsoringConfig:
    """Configuration dataclass for ubuntu-sponsoring."""
    # requirements needed to install Ubuntu Sponsoring
    base_system_requirements: tuple = ("software-properties-common",)
    # system runtime requirements
    runtime_dependencies: tuple = ("apache2",)
    # ubuntu-sponsoring itself
    primary_dependencies: tuple = ("ubuntu-sponsoring",)
    # available PPAs
    ppa_mapping: dict[str, str] = field(default_factory=lambda: ({
            "development": "https://ppa.launchpadcontent.net/ubuntu-sponsors/sponsoring-report-develop/ubuntu/",
            "release": "https://ppa.launchpadcontent.net/ubuntu-sponsors/sponsoring-report/ubuntu/"
        }))
    ppa_gpg_id: str = "7db129e4e7451878"
    # supported release
    valid_release: str = "jammy"
    valid_config_keys: tuple = ("branch", "lp-secret-id")
    port: int = 8080
    creds_path: str = "/var/lib/ubuntu-sponsoring/.config/ubuntu-sponsoring/sponsoring.credentials"
    apache_vhost: dict[str, Path] = field(default_factory=lambda: ({
        "destination": Path("/etc/apache2/sites-available/ubuntu-sponsoring-vhost.conf"),
        "link": Path("/etc/apache2/sites-enabled/ubuntu-sponsoring-vhost.conf"),
        "source": Path("ubuntu-sponsoring-vhost.conf")
    }))
    apache_directory: dict[str, Path] = field(default_factory=lambda : ({
        "destination": Path("/etc/apache2/conf-available/ubuntu-sponsoring-directory.conf"),
        "link": Path("/etc/apache2/conf-enabled/ubuntu-sponsoring-directory.conf"),
        "source": Path("ubuntu-sponsoring-directory.conf")
    }))
    apache_ports_conf: Path = Path("/etc/apache2/ports.conf")
    services: list[str] = field(default_factory=lambda : (
        ["ubuntu-sponsoring.timer", "apache2.service"]))
