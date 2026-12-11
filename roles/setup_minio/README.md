# setup_minio role

This role allows the deployment of [Minio](https://min.io/). Minio is a S3 compatible storage provisioner.

Role tasks:
  - Validates requirements
  - Creates a Minio deployment
  - Creates a service for the deployment
  - Creates an initial S3 bucket
  - Exposes the service through an OpenShift Route
  - Optionally creates an S3 credentials Secret for backup tools (OADP/Velero)

## Variables

| Variable                               | Default                       | Required   | Description                                         |
| -------------------------------------- | ----------------------------- | ---------- | ----------------------------------------------------|
| sm_minio_image                         | cgr.dev/chainguard/minio      | No         | Default Minio server image                          |
| sm_minio_client                        | cgr.dev/chainguard/minio-client| No        | Default Minio client image                          |
| sm_claim_size                          | 10Gi                          | No         | Requested storage for Minio                         |
| sm_storage_class                       | undefined                     | install only | A storage Class with Support for RWX volumes        |
| sm_namespace                           | minio                         | No         | Deployment Namespace                                |
| sm_access_key_id                       | empty                         | Yes        | Minio's Initial Username                            |
| sm_access_key_secret                   | empty                         | Yes        | Minio's Initial Password                            |
| sm_bucket_name                         | minio                         | No         | Initial Bucket name                                 |
| sm_action                              | install                       | No         | Role's action: install or cleanup                   |
| sm_service_type                        | NodePort                      | No         | Type of service: NodePort, LoadBalancer or ClusterIP |
| sm_route_enabled                       | true                          | No         | Expose the service through an OpenShift Route       |
| sm_route_name                          | s3                            | No         | Name of the OpenShift Route                         |
| sm_route_host                          | empty                         | No         | Route host, defaults to the computed domain         |
| sm_create_credentials                  | false                         | No         | Create an S3 credentials Secret for OADP/Velero    |
| sm_credentials_name                    | cloud-credentials             | No         | Name of the credentials Secret                      |
| sm_credentials_namespace               | empty (sm_namespace)          | No         | Namespace of the credentials Secret                 |

## Role requirements
  - A storage class with Support for ReadWriteMany volumes. NFS based providers are sufficient for this. The PVC bound will fail if RWX mode is not supported.
  - 10Gi available in the defined StorageClass
  - When enabling the service to use an external IP (`sm_service_type: LoadBalancer`) MetalLB operator is required to be installed and configured in the cluster.

## Usage example

See below for some examples of how to use the setup_minio role to deploy Minio.

Passing the variables at role level:
```yaml
- name: "Setup Minio deployment"
  ansible.builtin.include_role:
    name: redhatci.ocp.setup_minio
  vars:
    sm_minio_image: cgr.dev/chainguard/minio
```

Deploy Minio and issue the S3 credentials Secret consumed by OADP's DataProtectionApplication:
```yaml
- name: "Setup Minio deployment for backups"
  ansible.builtin.include_role:
    name: redhatci.ocp.setup_minio
  vars:
    sm_storage_class: ocs-storagecluster-cephfs
    sm_access_key_id: "changeme"
    sm_access_key_secret: "changeme"
    sm_create_credentials: true
    sm_credentials_namespace: openshift-adp
```

Remove resources created by the role:
```yaml
- name: "Remove the Minio deployment"
  ansible.builtin.include_role:
    name: redhatci.ocp.setup_minio
  vars:
    sm_action: cleanup
    sm_create_credentials: true
    sm_credentials_namespace: openshift-adp
```

Note that the credentials Secret is only deleted when `sm_create_credentials`
is true on cleanup. If the Secret was created with a custom
`sm_credentials_name`/`sm_credentials_namespace`, cleanup must reuse those same
values so the role removes the right Secret.

# Access the Minio

See below how to consume the services provided by Minio.

## From other namespaces:
  - http://\<service_name\>.\<namespace\>:9000

## From outside the cluster:

### When using the Route (default, `sm_route_enabled: true`)

The role creates a plain HTTP Route named after `sm_route_name` with an explicit
host of the form `s3.minio.<ingress domain>`, so Minio is reachable at:

  - http://s3.minio.apps.\<cluster\>

Set `sm_route_host` to override the computed host (for example when serving the
Route through a different domain). The role never writes back to this option:
the computed host is stored in the internal `sm_route_host_fact` fact, so repeated
role invocations always recompute it from the current `sm_route_host`.
Run `oc get route` to display it:

```
$ oc get route -n minio
NAME   HOST/HOST                       PORT    SERVICES        TERMINATION
s3     s3.minio.apps.example.com       http    minio-service
```

> NOTE: The Route serves plain HTTP (no TLS termination), which is the form
> expected by the S3 clients used during backup validation.

### When using LoadBalancer or NodePort
> NOTE: The variable `sm_service_type: LoadBalancer` is required to enable external access to the service.

Get the external IP assigned and port to the Kubernetes service. In the command shown below is 10.20.30.40:9000
```
$ oc get svc
NAME            TYPE           CLUSTER-IP      EXTERNAL-IP   PORT(S)          AGE
minio-service   LoadBalancer   172.30.108.47   10.20.30.40   9000:31203/TCP   28m
```

Use the endpoint to connect:
  - http://\<external-ip\>:\<port\>

### When using NodePort service type

Get a node IP and the node port assigned to the Kubernetes service. In the command shown below it is 192.168.X.Y and 30521
```
$ oc get nodes -o custom-columns=INTERNAL-IP:status.addresses[0].address

INTERNAL-IP
192.168.X.Y
...

$ oc get svc
NAME            TYPE       CLUSTER-IP       EXTERNAL-IP   PORT(S)          AGE
minio-service   NodePort   172.30.251.192   <none>        9000:30521/TCP   8s
```

Use the endpoint to connect:
  - http://\<node-ip\>:\<node_port\>

# S3 credentials for OADP

When `sm_create_credentials` is true, the role creates a Secret
(`sm_credentials_name`, default `cloud-credentials`) holding an AWS style
credentials profile built from `sm_access_key_id`/`sm_access_key_secret`. An
OADP DataProtectionApplication can reference this Secret in the
`backupLocations.velero.credentials` field to authenticate against the Minio
instance (with `s3Url` pointing to the Route endpoint and
`s3ForcePathStyle: true`). The credentials namespace is created by the role
when it does not exist yet.

# References

* [dci-openshfit-agent](https://github.com/redhat-cip/dci-openshift-agent/): An agent that allows the deployment of OCP clusters, it is integrated with DCI (Red Hat Distributed CI).
* [dci-openshfit-app-agent](https://github.com/redhat-cip/dci-openshift-app-agent/): An agent that allows the deployment of workloads and certification testing on top OCP clusters, it is integrated with DCI (Red Hat Distributed CI).
