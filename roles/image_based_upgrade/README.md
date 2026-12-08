# image_based_upgrade

Performs an Image-Based Upgrade (IBU) of a single-node OpenShift cluster by
driving the Lifecycle Agent (LCA) directly, and writes a phase-level timing
report.

The role applies and polls the `ImageBasedUpgrade` CR for the Prep and Upgrade
stages. **No ACM policies, ClusterGroupUpgrades or GitOps labels are involved.**
Rollback is a separate rollback-only run.

The SNO is reached with `ibu_sno_kubeconfig`, the hub with
`ibu_hub_kubeconfig`.

## What it does

1. Records the starting OCP version from the SNO `ClusterVersion`.
2. Installs/checks OADP and the Lifecycle Agent with `redhatci.ocp.olm_operator`.
3. Ensures OADP has a `DataProtectionApplication` (the `oadpContent`
   Backup/Restore targets a `default` BackupStorageLocation). An existing DPA is
   left untouched; otherwise one is built from the hub NooBaa OBC.
4. Optionally creates the standard ACM klusterlet Backup/Restore ConfigMap
   (`oadp-cm`) and references it from `oadpContent`.
5. Optionally writes the SNO CatalogSource into a ConfigMap and references it
   from `extraManifests`, so DU operators resolve after the pivot
   (`ibu_manage_catalogsources`).
6. Resolves the seed image registry (hub route or external), derives the seed
   image reference when `ibu_seed_image` is empty
   (`<registry>/openshift/seed_<site>:<version>`), adds the registry to the SNO
   `insecureRegistries` when needed, and creates the LCA pull Secret.
7. Applies `ImageBasedUpgrade` with `stage: Prep`, waits for `PrepCompleted`,
   sets `stage: Upgrade` and waits for `UpgradeCompleted`. It tolerates the API
   outage during the pivot and reports the LCA Failed conditions.
8. Collects the IBU timing and writes the report (PrePivot, reboot, PostPivot,
   LCA total) when `ibu_output_dir` is set.
9. With `ibu_rollback_only`, patches `stage: Rollback` and waits; the CR is left
   at `Rollback` unless `ibu_rollback_set_idle` is true.

## Requirements

- `oc` on `PATH` on the controller.
- The `kubernetes.core` collection.
- A hub NooBaa ObjectBucketClaim (default `ibu` in `openshift-storage`) when no
  DPA exists yet.
- The seed image OCP version (`ibu_seed_version`). The image reference is
  derived from the seed registry unless `ibu_seed_image` is set.
- Hub registry: a `registry-user` service account in `openshift`; external
  registry: `ibu_seed_registry` plus `ibu_seed_registry_authfile`.

## Role Variables

Name                              | Required | Default               | Description
--------------------------------- | -------- | --------------------- | -----------
ibu_hub_kubeconfig                | Yes      |                       | Kubeconfig of the hub cluster (full upgrade).
ibu_sno_kubeconfig                | Yes      |                       | Kubeconfig of the single-node cluster.
ibu_site                          | Yes      |                       | Site name, used in the timing report filename.
ibu_seed_image                    | No       | `""` (derived)        | Seed image reference; empty derives `<registry>/openshift/seed_<site>:<version>`.
ibu_seed_version                  | Yes      |                       | Seed image OCP version (`seedImageRef.version`).
ibu_install_operators             | No       | `false`               | Install OADP and LCA; otherwise check only.
ibu_operators_source              | No       | `redhat-operators`    | CatalogSource used to install the operators.
ibu_oadp_namespace                | No       | `openshift-adp`       | OADP namespace.
ibu_lca_namespace                 | No       | `openshift-lifecycle-agent` | LCA namespace.
ibu_lca_channel                   | No       | `stable`              | LCA channel.
ibu_object_bucket_claim           | No       | `ibu`                 | Hub NooBaa OBC used to create a DPA when none exists.
ibu_storage_namespace             | No       | `openshift-storage`   | Namespace of the hub ObjectBucketClaim.
ibu_backup_s3_insecure            | No       | `false`               | Skip TLS verification for the HTTPS S3 endpoint (self-signed cert).
ibu_manage_oadp_content           | No       | `false`               | Create the standard ACM klusterlet `oadp-cm` ConfigMap.
ibu_manage_catalogsources         | No       | `false`               | Preserve the SNO CatalogSource and reference it from `extraManifests`.
ibu_catalogsource_name            | No       | `redhat-operators`    | SNO CatalogSource to preserve across the pivot.
ibu_catalogsource_namespace       | No       | `openshift-marketplace` | Namespace of `ibu_catalogsource_name`.
ibu_oadp_content                  | No       | `[]`                  | Extra `oadpContent` entries (`{name, namespace}`).
ibu_extra_manifests               | No       | `[]`                  | Extra `extraManifests` entries (`{name, namespace}`).
ibu_seed_registry                 | No       | `""` (hub registry)   | External seed image registry `host[:port]`.
ibu_seed_registry_authfile        | No       | `""`                  | Authfile with the external registry credentials.
ibu_seed_registry_insecure        | No       | `false`               | Add the external registry to SNO `insecureRegistries`.
ibu_rollback_only                 | No       | `false`               | Run only the direct LCA rollback and skip Prep/Upgrade.
ibu_rollback_set_idle             | No       | `false`               | Move to Idle after rollback (deletes troubleshooting state).
ibu_output_dir                    | No       | `""`                  | Directory for the timing report. Empty skips the report file.

## Facts set

Name                        | Description
--------------------------- | -----------
ibu_ocp_version_pre_upgrade | Starting OCP version captured before the upgrade.
ibu_seed_image_registry     | Registry the seed image is pulled from.
ibu_hub_registry            | Host of the hub image registry route (hub registry only).
ibu_ocp_version_current     | OCP version reported after the upgrade.
ibu_ocp_version_target      | Seed image version from the IBU CR.

## Example

```yaml
- name: Perform the Image-Based Upgrade
  ansible.builtin.include_role:
    name: redhatci.ocp.image_based_upgrade
  vars:
    ibu_hub_kubeconfig: /home/dci/clusterconfigs-hub/kubeconfig
    ibu_sno_kubeconfig: /home/dci/clusterconfigs-sno1/kubeconfig
    ibu_site: sno1
    ibu_seed_image: registry.example.lab:5000/openshift/seed_sno1:4.18.59
    ibu_seed_version: "4.18.59"
    ibu_seed_registry: registry.example.lab:5000
    ibu_seed_registry_authfile: /path/to/pull-secret.json
    ibu_seed_registry_insecure: true
    ibu_backup_s3_insecure: true
    ibu_manage_oadp_content: true
    ibu_manage_catalogsources: true
    ibu_catalogsource_name: mirrored-redhat-operators
    ibu_output_dir: "{{ job_logs.path }}"
```

Rollback as a separate run:

```yaml
- name: Roll back the Image-Based Upgrade
  ansible.builtin.include_role:
    name: redhatci.ocp.image_based_upgrade
  vars:
    ibu_rollback_only: true
    ibu_sno_kubeconfig: /home/dci/clusterconfigs-sno1/kubeconfig
    # ibu_rollback_set_idle: true   # to allow a new upgrade; deletes troubleshooting state
```
