# Contributing

## Setup

To make contributions to this charm, you'll need a working `juju` setup. You can follow [the 3.6 version tutorial](https://documentation.ubuntu.com/juju/3.6/tutorial/) which runs on top of [`multipass`](https://canonical.com/multipass). Alternatively, if you plan on doing more `juju` work locally, utilizing the [`lxd` cloud](https://documentation.ubuntu.com/juju/3.6/reference/cloud/list-of-supported-clouds/the-lxd-cloud-and-juju/#cloud-lxd) with `juju` installed as a `snap` on your systems is quick and easy. Just remember that if you're _not_ doing `juju` work, to turn off your controller node.

## Python side

`Ubuntu-sponsoring-charm` utilizes `uv` for Python package management. see the `pyproject.toml` for the `dev` requirements. 

`Ubuntu-sponsoring-charm` also utilizes vendored `charmlibs` via `charmcraft.` These are _vendored into the source_. However, due to the fun pathing, they will likely show up incorrectly in your editor, and may cause tests to fail without mocking.

## Testing

TODO -- will be implemented with `pytest` because it's a nice framework.

## Build the charm

Build the charm in this git repository using:

```shell
charmcraft pack
```

## Manual Test
See `Deploying the Application` in the README.md. it "Should Just Work":TM:

