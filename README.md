# ILM Keycloak Optimized

> This repository is part of the commercial open-source project ILM. You can find more information about the project at the [ILM](https://github.com/OmniTrustILM/ilm) repository, including the contribution guide.

This repository builds an optimized Keycloak container image for ILM, based on the official Keycloak image.

This image targets Keycloak `26.8.4` using the official
`quay.io/keycloak/keycloak:26.8.4-1` base image. The corresponding ILM image
version is `26.8.4-0`.

The image enables Keycloak's experimental `cimd` feature, so MCP clients can identify themselves with
[Client ID Metadata Documents](https://www.keycloak.org/securing-apps/mcp-authz-server). Every realm then
advertises this support in its metadata, but accepts such client IDs only when its client policies use the
`client-id-metadata-document` executor. Clients that prefer it, such as Claude, try it instead of dynamic client
registration, so a realm that relies on dynamic registration for these clients also needs that policy.

It also enables the preview features `token-exchange-delegation` and `parameterized-scopes` for RFC 8693
delegation: a token exchange can then name the acting client in an `act` claim when the user's token allows that
client through the built-in `delegation:client` scope. Existing realms are not changed. A realm created afterwards
gets the `delegation:client` and `delegation:user` client scopes as default optional scopes, unless its import lists
client scopes explicitly.

## Container image

The image is published as `hub.omnitrustregistry.com/ilm/keycloak-optimized`.
The Helm chart uses `hub.omnitrustregistry.com/ilm/keycloak-optimized:26.8.4-0`.

## Helm chart

The chart [`keycloak-internal`](deploy/charts/keycloak-internal/README.md) installs this image with the ILM realm. It is published as
`oci://hub.omnitrustregistry.com/ilm-helm/keycloak-internal`, and the ILM umbrella chart in
[helm-charts](https://github.com/OmniTrustILM/helm-charts) includes it.

The render tests need Helm and Python:

```bash
python3 -m pip install -r deploy/tests/requirements.txt
python3 -m unittest discover -s deploy/tests -p 'test_*.py' -v
```

## CI and publishing

Pull requests use the shared ILM [container test workflow](https://github.com/OmniTrustILM/.github/blob/main/.github/workflows/containers-test.yml).
Pushes to `main` and release tags use the shared [container publishing workflow](https://github.com/OmniTrustILM/.github/blob/main/.github/workflows/containers-build-and-push.yml).
These workflows build `linux/amd64` and `linux/arm64` images and use the central ILM vulnerability policy. Publishing signs the images with Cosign and updates the registry README.

Publishing requires the `CONTAINER_REGISTRY_USERNAME`, `CONTAINER_REGISTRY_PASSWORD`,
`COSIGN_PRIVATE_KEY`, and `COSIGN_PASSWORD` secrets. PR builds require no registry or signing secrets.

Pull requests that change the chart also use the shared [chart test workflow](https://github.com/OmniTrustILM/.github/blob/main/.github/workflows/charts-test.yml),
which lints the chart and installs it on kind with the image built from the pull request. The shared
[chart publishing workflow](https://github.com/OmniTrustILM/.github/blob/main/.github/workflows/charts-publish.yml) publishes and signs a changed chart:
a push to `main` publishes only a version that ends in `-develop`, a tag only a version without that suffix.

## Release

Image versions have the form `X.Y.Z-N`: the Keycloak version and a build number that starts at 0.

1. Create a branch whose name starts with `release`, such as `release/26.8.4-1`. The chart test accepts a release version only from such a branch.
2. In `deploy/charts/keycloak-internal`, set `version` and `appVersion` in `Chart.yaml`, `image.tag` in `values.yaml`, and the `image.tag` row and
   the Keycloak image and chart versions in the upgrade section of `README.md` to the new version. The `ilm` chart version there stays.
   Update the versions in this file.
3. Merge the pull request, then tag the merge commit with the version. The tag publishes the image and the chart.
4. Check that both workflow runs passed before you roll out the chart.

To release only the chart, set just its `version` to `X.Y.Z-N-M`, such as `26.8.4-0-1`, and use that version as the tag. The tag also
publishes the image of the tagged commit as `X.Y.Z-N-M` and moves the image tag `latest` to it.

After a release, the next change of the chart sets its `version` to a development version, such as `26.8.4-0-1-develop`.

For more information on optimized Keycloak builds, refer to:
- [Configuring Keycloak](https://www.keycloak.org/server/configuration)
- [Running Keycloak in a container](https://www.keycloak.org/server/containers)
