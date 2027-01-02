# Internal Keycloak Authorization - ILM

> This repository is part of the commercial open-source project ILM. You can find more information about the project at [ILM](https://github.com/OmniTrustILM/ilm) repository, including the contribution guide.

This is the [Helm](https://helm.sh/) chart of the bundled Keycloak. The umbrella chart [`ilm`](https://github.com/OmniTrustILM/helm-charts/tree/main/charts/ilm) installs it as the dependency `keycloakInternal`: there, set the values of this chart under the key `keycloakInternal` and the `global` values at the top level. The sections below install the chart alone.

## Prerequisites
- A Kubernetes version that the Kubernetes project still maintains
- Helm 3.8.0+
- PostgreSQL 14–18 (see [supported databases](https://www.keycloak.org/server/db#_supported_databases))

## Using this Chart

### Installation

**Create namespace**

We’ll need to define a Kubernetes namespace where the resources created by the Chart should be installed:
```bash
kubectl create namespace ilm
```

**Create `values.yaml`**

> **Note**
> You can also use `--set` options to apply configuration for the chart.

Copy the default `values.yaml` from the Helm chart and modify the values accordingly:
```bash
helm show values oci://hub.omnitrustregistry.com/ilm-helm/keycloak-internal --version <version> > values.yaml
```
Now edit the `values.yaml` according to your desired state. See [Configurable parameters](#configurable-parameters) for more information.

**Install**

For the basic installation, run:
```bash
helm install --namespace ilm -f values.yaml ilm-keycloak-internal oci://hub.omnitrustregistry.com/ilm-helm/keycloak-internal --version <version>
```

Replace `<version>` with a released version of the chart and always name it. Every version of this chart has a suffix, such as `26.8.4-0`, which Helm reads as a pre-release, so without `--version` Helm can install a development version.

When you install the chart alone, also set `global.database.pgBouncer.enabled` to `false`, unless you run PgBouncer yourself. Otherwise the chart connects to `pg-bouncer-service` and does not use the host and port in `database`. Set `global.hostName` too: the public address of Keycloak comes only from it, not from `ilm.hostName`.

**Save your configuration**

Always make sure you save the `values.yaml` and all `--set` and `--set-file` options you used. You will need to use the same options when you upgrade to new versions with Helm. In case you are changing the configuration, save the new configuration.

### Upgrade

> **Warning**
> Be sure that you always save your previous configuration!

The chart uses `keycloak-optimized:26.8.4-0`.

Upgrading from Keycloak 26.4.x to 26.8.x requires authentication downtime: [Keycloak minor upgrades require all old instances to stop before database migration](https://www.keycloak.org/docs/latest/upgrading/index.html#_prep_migration). The Deployment uses rolling updates, so stop the old pods explicitly before upgrading. Suspend any autoscaler or external reconciler that could restart them during this maintenance window.

Set the namespace and the Helm release that owns Keycloak (`ilm-keycloak-internal` for the standalone example, or your ILM release name when bundled). The selector below assumes the default `nameOverride: keycloak-internal`; adjust it if you changed that value.

```bash
keycloak_namespace=ilm
keycloak_release=ilm-keycloak-internal
keycloak_replicas=$(kubectl get deployment/keycloak-internal-deployment --namespace "$keycloak_namespace" -o jsonpath='{.spec.replicas}')

kubectl scale deployment/keycloak-internal-deployment --namespace "$keycloak_namespace" --replicas=0
kubectl wait --for=delete pod --namespace "$keycloak_namespace" --selector "app.kubernetes.io/instance=$keycloak_release,app.kubernetes.io/name=keycloak-internal" --timeout=180s
```

Continue only after the wait succeeds and every old Keycloak pod has terminated. Back up the Keycloak database, configuration, and themes at this point; rolling back the migrated database requires restoring that backup.

Saved values override the new chart defaults. Before upgrading, set `image.tag` to `26.8.4-0` for a standalone installation, or `keycloakInternal.image.tag` to `26.8.4-0` when bundled with ILM.

Upgrade the matching chart with those saved values. For a standalone installation:

```bash
helm upgrade --namespace "$keycloak_namespace" -f values.yaml "$keycloak_release" oci://hub.omnitrustregistry.com/ilm-helm/keycloak-internal --version 26.8.4-0
```

For Keycloak bundled with ILM, first complete the other steps in [To 2.21.0](https://github.com/OmniTrustILM/helm-charts/blob/main/charts/ilm/docs/upgrading.md#to-2210). Without them, the upgrade fails halfway. Then use your ILM values and release name:

```bash
helm upgrade --namespace "$keycloak_namespace" -f values.yaml "$keycloak_release" oci://hub.omnitrustregistry.com/ilm-helm/ilm --version 2.21.0
```

After the upgrade succeeds, restore the original replica count explicitly, wait for readiness, and resume any suspended autoscaler or reconciler:

```bash
kubectl scale deployment/keycloak-internal-deployment --namespace "$keycloak_namespace" --replicas="$keycloak_replicas"
kubectl rollout status deployment/keycloak-internal-deployment --namespace "$keycloak_namespace" --timeout=300s
```

This chart no longer has the values `autoscaling.minReplicas`, `autoscaling.maxReplicas` and `autoscaling.targetCPUUtilizationPercentage`. Nothing read them; remove them from your `values.yaml`.

`nodeSelector`, `tolerations` and `affinity` now apply to the pod. If your `values.yaml` already has one of them, it takes effect with the upgrade.

### Uninstall

You can use the `helm uninstall` command to uninstall the application:
```bash
helm uninstall --namespace ilm ilm-keycloak-internal
```

## Configurable parameters

You can find current values in the [values.yaml](values.yaml).
You can also specify each parameter using the `--set` or `--set-file` argument to `helm install`.

### Global parameters

Global values are used to define common parameters for the chart and all its sub-charts by exactly the same name.

| Parameter                                 | Default value          | Description                                                        |
|-------------------------------------------|------------------------|--------------------------------------------------------------------|
| global.replicaCount                       | `1`                    | Number of replicas. The default `1` takes precedence over `replicaCount` |
| global.image.registry                     | `""`                   | Global docker registry name                                        |
| global.image.repository                   | `""`                   | Global docker image repository name                                |
| global.image.pullSecrets                  | `[]`                   | Global array of secret names for image pull                        |
| global.volumes.ephemeral.type             | `""`                   | Global ephemeral volume type to be used                            |
| global.volumes.ephemeral.sizeLimit        | `""`                   | Global ephemeral volume size limit                                 |
| global.volumes.ephemeral.storageClassName | `""`                   | Global ephemeral volume storage class name for `storage` type      |
| global.volumes.ephemeral.custom           | `{}`                   | Global custom definition of the ephemeral volume for `custom` type |
| global.database.type                      | `""`                   | Type of the database, currently only `postgresql` is supported     |
| global.database.host                      | `""`                   | Host where the database is located                                 |
| global.database.port                      | `""`                   | Port on which the database is listening                            |
| global.database.name                      | `""`                   | Database name                                                      |
| global.database.username                  | `""`                   | Username to access the database                                    |
| global.database.password                  | `""`                   | Password to access the database                                    |
| global.database.pgBouncer.enabled         | `true`                 | Enable pgBouncer for database connection pooling and management    |
| global.database.pgBouncer.host            | `"pg-bouncer-service"` | Host where the pgBouncer is located                                |
| global.database.pgBouncer.port            | `5432`                 | Port on which the pgBouncer is listening                           |
| global.trusted.certificates               | `""`                   | List of additional CA certificates that should be trusted          |
| global.trusted.platformSecret             | not set                | With `true`, the chart reads the Secret `trusted-certificates` of the `ilm` chart when `global.trusted.certificates` and `trusted.certificates` are empty. The `ilm` chart sets this value. A change of certificates that are set only under `core` does not restart Keycloak |
| global.hostName                           | `""`                   | Global hostname of the running instance                            |
| global.feAdministrator.postLogoutUrl      | `""`                   | Allowed address after sign-out, for a UI served from another address; empty uses `ilm.redirectUri.postLogout`. See [Address after sign-out](#address-after-sign-out) |
| global.keycloak.clientSecret              | `""`                   | Keycloak OIDC client secret to be used for ILM              |
| global.mcp.enabled                        | `false`                | Adds the MCP server's objects to the realm in `managed` mode, see [MCP server objects](#mcp-server-objects) |
| global.mcp.identity.mode                  | `managed`              | `managed` adds MCP's objects to the realm; `external` adds nothing |
| global.mcp.clientSecret                   | `""`                   | Client secret of `ilm-mcp`; empty lets Keycloak generate one       |
| global.mcp.cimd.enabled                   | `true`                 | Adds the `mcp-cimd` client policy, which accepts MCP clients identified by a Client ID Metadata Document |
| global.mcp.delegation.group               | `""`                   | Lets MCP act only for the members of this group, which the import creates; empty allows every user |
| global.admin.username                     | `""`                   | Initial administrator username                                     |
| global.admin.password                     | `""`                   | Initial administrator password                                     |
| global.admin.name                         | `""`                   | Initial administrator first name                                   |
| global.admin.surname                      | `""`                   | Initial administrator last name                                    |
| global.admin.email                        | `""`                   | Initial administrator email                                        |
| global.initContainers                     | `[]`                   | Global init containers                                             |
| global.sidecarContainers                  | `[]`                   | Global sidecar containers                                          |
| global.additionalVolumes                  | `[]`                   | Global additional volumes                                          |
| global.additionalVolumeMounts             | `[]`                   | Global additional volume mounts                                    |
| global.additionalPorts                    | `[]`                   | Global additional ports                                            |
| global.additionalEnv.variables            | `[]`                   | Global additional environment variables                            |
| global.additionalEnv.secrets              | `[]`                   | Global additional environment secrets                              |
| global.additionalEnv.configMaps           | `[]`                   | Global additional environment config maps                          |

### Local parameters

The following values may be configured:

| Parameter                                      | Default value                          | Description                                                                                                            |
|------------------------------------------------|----------------------------------------|------------------------------------------------------------------------------------------------------------------------|
| trusted.certificates                           | `""`                                   | List of additional CA certificates that should be trusted                                                              |
| nameOverride                                   | `keycloak-internal`                    | Override for the chart name. Used as the `app.kubernetes.io/name` selector label value and as input to the fullname helper. Pinned to keep selectors stable across chart renames; changing this requires manual cleanup of existing Deployments. |
| fullnameOverride                               | `""`                                   | Override for the fully qualified app name.                                                                             |
| image.registry                                 | `hub.omnitrustregistry.com`            | Docker registry name for the image                                                                                     |
| image.repository                               | `ilm`                                  | Docker image repository name                                                                                           |
| image.name                                     | `keycloak-optimized`                   | Docker image name                                                                                                      |
| image.tag                                      | `26.8.4-0`                             | Docker image tag                                                                                                       |
| image.digest                                   | `""`                                   | Docker image digest, will override tag if specified                                                                    |
| image.pullPolicy                               | `IfNotPresent`                         | Image pull policy                                                                                                      |
| image.pullSecrets                              | `[]`                                   | Array of secret names for image pull                                                                                   |
| image.command                                  | `[]`                                   | Override the default command                                                                                           |
| image.args                                     | `[start, --optimized, --import-realm]` | Override the default args                                                                                              |
| image.securityContext.runAsNonRoot             | `true`                                 | Run the container as non-root user                                                                                     |
| image.securityContext.readOnlyRootFilesystem   | `true`                                 | Run the container with read-only root filesystem                                                                       |
| image.securityContext.allowPrivilegeEscalation | `false`                                | Do not allow privilege escalation for the container                                                                    |
| image.securityContext.capabilities.drop        | `["ALL"]`                              | Drop all Linux capabilities                                                                                            |
| image.securityContext.seccompProfile.type      | `RuntimeDefault`                       | Seccomp profile type for the container                                                                                 |
| image.resources                                | `{}`                                   | The resources for the container                                                                                        |
| curl.image.*                                   | see `values.yaml`                      | Image of the `helm test` Pod. Only `registry`, `repository`, `name`, `tag` and `digest` are read                       |
| podLabels                                      | `{}`                                   | Labels to be added to the pod                                                                                          |
| podAnnotations                                 | `{}`                                   | Annotations to be added to the pod                                                                                     |
| podSecurityContext.seccompProfile.type         | `RuntimeDefault`                       | Seccomp profile type for the pod                                                                                       |
| nodeSelector                                   | `{}`                                   | Node selector of the pod                                                                                               |
| tolerations                                    | `[]`                                   | Tolerations of the pod                                                                                                 |
| affinity                                       | `{}`                                   | Affinity of the pod                                                                                                    |
| autoscaling.enabled                            | `false`                                | Leaves `replicas` out of the Deployment, so that an autoscaler of your own controls it. This chart does not render an autoscaler |
| database.type                                  | `"postgresql"`                         | Type of the database, currently only `postgresql` is supported                                                                   |
| database.host                                  | `"host.docker.internal"`               | Host where the database is located                                                                                               |
| database.port                                  | `5432`                                 | Port on which the database is listening                                                                                          |
| database.name                                  | `"ilmdb"`                              | Database name                                                                                                                    |
| database.username                              | `"ilmuser"`                            | Username to access the database                                                                                                  |
| database.password                              | `"your-strong-password"`               | Password to access the database                                                                                                  |
| replicaCount                                   | `1`                                    | Number of replicas, used only when `global.replicaCount` is empty (`""`)                                                         |
| volumes.ephemeral.type                         | `memory`                               | Ephemeral volume type to be used                                                                                       |
| volumes.ephemeral.sizeLimit                    | `"10Mi"`                               | Ephemeral volume size limit                                                                                            |
| volumes.ephemeral.storageClassName             | `""`                                   | Ephemeral volume storage class name for `storage` type                                                                 |
| volumes.ephemeral.custom                       | `{}`                                   | Custom definition of the ephemeral volume for `custom` type                                                            |
| logging.level                                  | `"INFO"`                               | Allowed values are `fatal`, `error`, `warn`, `info`, `debug`, `trace`, `all`, or `off`                                 |
| service.type                                   | `"ClusterIP"`                          | Type of the service that is exposed                                                                                    |
| service.port                                   | `8080`                                 | Port number of the exposed service                                                                                     |
| createDbSchema                                 | `true`                                 | Creates the schema for Keycloak in the database with a simple `postStart` hook                                         |
| serviceAccount.create                          | `true`                                 | Specifies whether a service account should be created                                                                  |
| serviceAccount.annotations                     | `{}`                                   | Annotations to add to the service account                                                                              |
| serviceAccount.name                            | `"keycloak-internal-sa"`               | The name of the service account to use. If not set and create is true, a name is generated using the fullname template |

#### Customization parameters

| Parameter                | Default value | Description                        |
|--------------------------|---------------|------------------------------------|
| initContainers           | `[]`          | Init containers                    |
| sidecarContainers        | `[]`          | Sidecar containers                 |
| additionalVolumes        | `[]`          | Additional volumes                 |
| additionalVolumeMounts   | `[]`          | Additional volume mounts           |
| additionalPorts          | `[]`          | Additional ports                   |
| additionalEnv.variables  | `[]`          | Additional environment variables   |
| additionalEnv.secrets    | `[]`          | Additional environment secrets     |
| additionalEnv.configMaps | `[]`          | Additional environment config maps |

#### Parameters for associated containers

**ILM Keycloak theme**

| Parameter                                            | Default value               | Description                                         |
|------------------------------------------------------|-----------------------------|-----------------------------------------------------|
| theme.image.registry                                 | `hub.omnitrustregistry.com` | Docker registry name for the image                  |
| theme.image.repository                               | `ilm`                       | Docker image repository name                        |
| theme.image.name                                     | `keycloak-theme`            | Docker image name                                   |
| theme.image.tag                                      | `0.1.5`                     | Docker image tag                                    |
| theme.image.digest                                   | `""`                        | Docker image digest, will override tag if specified |
| theme.image.pullPolicy                               | `IfNotPresent`              | Image pull policy                                   |
| theme.image.pullSecrets                              | `[]`                        | Not read by this chart. Use `image.pullSecrets`     |
| theme.image.command                                  | `[]`                        | Override the default command for the container      |
| theme.image.args                                     | `[]`                        | Arguments passed to the entrypoint in the container |
| theme.image.securityContext.runAsNonRoot             | `true`                      | Run the container as non-root user                  |
| theme.image.securityContext.readOnlyRootFilesystem   | `true`                      | Run the container with read-only root filesystem    |
| theme.image.securityContext.allowPrivilegeEscalation | `false`                     | Do not allow privilege escalation for the container |
| theme.image.securityContext.capabilities.drop        | `["ALL"]`                   | Drop all Linux capabilities                         |
| theme.image.securityContext.seccompProfile.type      | `RuntimeDefault`            | Seccomp profile type for the container              |
| theme.image.resources                                | `{}`                        | Specify requests and limits for the image if needed |

#### Keycloak associated parameters

| Parameter                 | Default value | Description                                                                                                                                      |
|---------------------------|---------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| keycloak.dbSchema         | `"keycloak"`  | The database schema to be used                                                                                                                   |
| keycloak.admin.username   | `"admin"`     | Initial Keycloak master realm administrator username                                                                                             |
| keycloak.admin.password   | `"admin"`     | Initial Keycloak master realm administrator password                                                                                             |
| keycloak.httpRelativePath | `/kc`         | Set the path relative to `/` for serving resources. **Hardcoded in keycloak-optimized image, change only if you know what you are doing!**       |
| keycloak.httpEnabled      | `true`        | Enables the HTTP listener                                                                                                                        |
| keycloak.proxyHeaders     | `xforwarded`  | Should server accept `forwarded` or `xforwarded` values? See [official documentation](https://www.keycloak.org/server/all-config#category-proxy) |
#### ILM realm parameters

| Parameter                  | Default value            | Description                                                                           |
|----------------------------|--------------------------|---------------------------------------------------------------------------------------|
| ilm.admin.username         | `"ilm-admin"`            | Initial `superadmin` username                                                         |
| ilm.admin.password         | `"your-strong-password"` | Initial `superadmin` password                                                         |
| ilm.admin.name             | `"admin"`                | Initial `superadmin` first name                                                       |
| ilm.admin.surname          | `"ilm"`                  | Initial `superadmin` last name                                                        |
| ilm.admin.email            | `"admin@ilm.local"`      | Initial `superadmin` email                                                            |
| ilm.hostName               | `"ilm.local"`            | Hostname of the Root URL in the OIDC configuration, used when `global.hostName` is empty |
| ilm.clientSecret           | `"secret"`               | Keycloak OIDC client secret to be used for ILM                                        |
| ilm.redirectUri.login      | `"/api/login/oauth2/code/internal"` | Allowed redirect URI for login. **Change only if you know what you are doing!**       |
| ilm.redirectUri.postLogout | `"/administrator/"`      | Allowed redirect URI for post logout. **Change only if you know what you are doing!** |

##### Address after sign-out

`global.feAdministrator.postLogoutUrl` is the address that Keycloak lets users return to after sign-out, for example `https://ilm-ui.example.com/`. When it is empty, `ilm.redirectUri.postLogout` applies. Core sends the **Post Logout Url** of its OAuth2 provider at sign-out, so that one must be the same address; Keycloak refuses any other.

Keycloak imports the realm only when it does not exist yet, so a change of either value does not reach an existing realm. There, open the client `ilm` of the realm `ILM` in the Keycloak administration console and change **Valid post logout redirect URIs** by hand. With `realmImport.existingSecret`, the supplied realm must carry the address itself.

#### Probes parameters

For more details about probes, see the [Kubernetes documentation](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/).

| Parameter                                  | Default value | Description                                                                        |
|--------------------------------------------|---------------|------------------------------------------------------------------------------------|
| image.probes.liveness.enabled              | `false`       | Enable/disable liveness probe                                                      |
| image.probes.liveness.custom               | `{}`          | Custom liveness probe command. When defined, it will override the default command  |
| image.probes.liveness.initialDelaySeconds  | `30`          | Initial delay seconds for liveness probe                                           |
| image.probes.liveness.timeoutSeconds       | `5`           | Timeout seconds for liveness probe                                                 |
| image.probes.liveness.periodSeconds        | `10`          | Period seconds for liveness probe                                                  |
| image.probes.liveness.successThreshold     | `1`           | Success threshold for liveness probe                                               |
| image.probes.liveness.failureThreshold     | `3`           | Failure threshold for liveness probe                                               |
| image.probes.readiness.enabled             | `true`        | Enable/disable readiness probe                                                     |
| image.probes.readiness.custom              | `{}`          | Custom readiness probe command. When defined, it will override the default command |
| image.probes.readiness.initialDelaySeconds | `30`          | Initial delay seconds for readiness probe                                          |
| image.probes.readiness.timeoutSeconds      | `5`           | Timeout seconds for readiness probe                                                |
| image.probes.readiness.periodSeconds       | `10`          | Period seconds for readiness probe                                                 |
| image.probes.readiness.successThreshold    | `1`           | Success threshold for readiness probe                                              |
| image.probes.readiness.failureThreshold    | `3`           | Failure threshold for readiness probe                                              |
| image.probes.startup.enabled               | `true`        | Enable/disable startup probe                                                       |
| image.probes.startup.custom                | `{}`          | Custom startup probe command. When defined, it will override the default command   |
| image.probes.startup.initialDelaySeconds   | `15`          | Initial delay seconds for startup probe                                            |
| image.probes.startup.timeoutSeconds        | `5`           | Timeout seconds for startup probe                                                  |
| image.probes.startup.periodSeconds         | `10`          | Period seconds for startup probe                                                   |
| image.probes.startup.successThreshold      | `1`           | Success threshold for startup probe                                                |
| image.probes.startup.failureThreshold      | `45`          | Failure threshold for startup probe                                                |

### Additional parameters

Additional parameters may be found in the [values.yaml](values.yaml) and dependencies.
See dependent charts for the description of available parameters.

## Existing credential Secret

| Parameter | Default | Description |
| --- | --- | --- |
| `existingSecret` | `""` | Namespace-local Secret containing `username`, `password`, `database_host`, `database_port`, `database_name`, `database_user`, `database_password` |

A nonempty name takes precedence over inline credentials and suppresses the matching generated credential Secret. Empty keeps the current generated-Secret behavior. The referenced bundle must exist in the release namespace before the workload starts, and its name must differ from `keycloak-internal-secret`, the Secret that the chart generates. Secret contents are not read during rendering; update the workload explicitly after changing external credentials.

The bundle retains both master-administrator and database key schemas.

`database_host`, `database_port` and `database_name` must match the effective database values used to build `KC_DB_URL`. With pgBouncer enabled, use `global.database.pgBouncer.host` and `global.database.pgBouncer.port`; otherwise use the selected global/local database host and port. The database name must match the selected global/local `database.name`. The schema-creation script uses these bundle keys while Keycloak uses the value-built JDBC URL; inconsistent endpoints can create the schema in a different database. Helm does not read the Secret to verify this agreement.

| Parameter | Default | Description |
| --- | --- | --- |
| `realmImport.existingSecret` | `""` | Secret containing the complete realm JSON |
| `realmImport.key` | `ilm_realm.json` | Key mapped to `/opt/keycloak/data/import/ilm_realm.json` |

External realm input is independent of the credential bundle. It removes only the realm data from the generated ConfigMap; `create_schema.sh` and `createDbSchema` behavior remain. The JSON is used as supplied, without Helm template expansion. Preserve realm/user identities when adopting an existing realm. The file uses a read-only subPath mount and requires a workload restart to receive Secret changes.

When `global.keycloak.clientSecretRef` selects the client credential for Core's automatic provider registration, also set `realmImport.existingSecret` so the realm client uses the matching unchanged secret. This realm requirement applies even when provider registration is disabled. A client Secret reference with a generated inline realm is rejected.

## MCP server objects

With `global.mcp.enabled` and `global.mcp.identity.mode` `managed`, the generated realm also carries the MCP server's objects: the confidential client `ilm-mcp`, which exchanges a user's MCP token for an ILM token by delegation; the client scopes `mcp:access`, `ilm-mcp-upstream` and `delegation:client`; the client policies `mcp-pkce` and `mcp-cimd`; and the fine-grained admin permissions that let `ilm-mcp` act for every user, or only for the members of `global.mcp.delegation.group`. `mcp:access`, a default optional scope of the realm, gives tokens the audiences `https://<hostName>/mcp` and `ilm-mcp`. Keycloak needs the features `token-exchange-delegation`, `parameterized-scopes` and, while `global.mcp.cimd.enabled` is `true`, `cimd` for these objects. Features are build options, so the image must be built with them: `start --optimized` does not enable a feature the image lacks.

Keycloak imports the realm only when it does not exist yet, so an existing ILM realm receives neither these objects nor later changes of these values. [`scripts/mcp_realm.py`](scripts/mcp_realm.py) adds or corrects them in an existing realm with `enable`, whose options `--group NAME` and `--no-cimd` stand for `global.mcp.delegation.group` and `global.mcp.cimd.enabled: false`, and removes them with `cleanup`. With `realmImport.existingSecret`, the supplied realm must carry them itself.

A realm that holds the `mcp-cimd` client profile or policy fails every sign-in with HTTP 500 while Keycloak lacks the `cimd` feature. Before moving to an image without `cimd`, run `mcp_realm.py cleanup`, or set `global.mcp.cimd.enabled: false` and run `mcp_realm.py enable --no-cimd`. [MCP on an existing installation](https://github.com/OmniTrustILM/helm-charts/blob/main/charts/ilm/docs/upgrading.md#mcp-on-an-existing-installation) describes these operations for the ILM chart.
