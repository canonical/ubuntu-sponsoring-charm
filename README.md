# Ubuntu Sponsoring -- The Machine Charm

Machine charm http://sponsoring-reports.ubuntu.com/ statically generated site.

`ubuntu-sponsoring` is currently maintained as a Debian package available in the [`ubuntu-sponsoring-report` production PPA](https://code.launchpad.net/~ubuntu-sponsors/+archive/ubuntu/sponsoring-report) and [development ppa](https://launchpad.net/~ubuntu-sponsors/+archive/ubuntu/sponsoring-report-develop). The package is maintained by the [Ubuntu Sponsors team](https://launchpad.net/~ubuntu-sponsors).

## requirements
`ubuntu-sponsoring` is a Python3 based script. All dependencies are for `ubuntu-sponsoring` to run are in the [Debian Packaging](https://git.launchpad.net/ubuntu-sponsoring/tree/debian/control). To run `ubuntu-sponsoring` fully, Launchpad credentials are required. The current way of displaying the static site is via Apache HTTD via directory allow. 

## Launchpad Credentials
These are the generated Launchpad credentials served via a file. To add these to your `juju` setup:

* `juju add-secret lp-secret-id lp-creds#file=${PATH_TO_FILE}`
    * This will add the file as secret name `lp_secret_id`.
    * `lp_creds` is the key in the secrets key:value store.
    * the secret _must_ be added exactly as above or else the charm will fail to retrieve the secret
    * [read more about Juju secrets](https://documentation.ubuntu.com/juju/3.6/howto/manage-secrets/) 
* `juju add-secret` returns the secret URI. This is always formatted as `secret:${SECRET_ID}`
    * if you do not copy the URI presented, `secret_id` can by running `juju secrets`

## Apache configuration
The Apache HTTD webserver configuration is found in `conf`. This enable the directory read of the `ubuntu-sponsoring` home directory (`/var/lib/ubuntu-sponsoring`) as well as serving the directory over port 8080.

## Deployment
```
juju deploy ubuntu-sponsoring-charm && \
juju grant-secret lp-secret-id && \
juju config ubuntu-sponsoring-charm lp-secret-id=${SECRET_URI}
```

# TODOs
* Ability to configure the Apache HTTD Port (for direct serving over 80 or 443)
* Ability to plumb in certificates for directly serving HTTPS from this charm
* TESTS

