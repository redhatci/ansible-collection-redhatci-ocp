# kvirt

Boots and controls VMs running on **OpenShift Virtualization (kubevirt / kvirt)**
through Redfish, using the [`community.general.redfish_command`][redfish_command]
and [`community.general.redfish_info`][redfish_info] modules.

It is the `kvirt` member of the `redhatci.ocp.vendors` collection of vendor
roles and is meant to be used during **OpenShift Agent-Based Installer (ABI)**
installations, in the same way as the `dell`, `hpe`, `kvm`, `lenovo`,
`supermicro` and `zt` vendors: boot the nodes from the discovery ISO, then boot
them from disk once the ISO has been written.

## How it is selected

The vendor roles are dispatched from the inventory. Set `vendor: kvirt` on the
hosts (or groups) backed by OpenShift Virtualization VMs and the framework will
include `redhatci.ocp.vendors.kvirt` for you — for example from the `boot_iso`
and `boot_disk` roles:

```yaml
all:
  children:
    nodes:
      vars:
        vendor: kvirt
```

The vendor name is lower-cased before the role is resolved
(`redhatci.ocp.vendors.{{ vendor | lower }}`), so `kvirt`, `Kvirt` and `KVIRT`
all map to this role.

## Why `resource_id` matters

A single Redfish endpoint fronts **all** of the VMs on a host. Each VM is
exposed as its own Redfish resource identified by a unique id. This role sends
that id as `resource_id` on every Redfish command so each call targets the
correct VM:

```yaml
resource_id: "{{ hostvars[target_host]['kvm_uuid'] | default(omit) }}"
```

Without it, commands would be ambiguous (or rejected) when more than one VM is
reachable through the same `baseuri`. `default(omit)` is used so that, on
endpoints that expose a single resource, the parameter is simply left out.

## Required inventory variables

Set these per host (the role reads them for `target_host`, the host currently
being acted on):

| Variable        | Description                                                        |
| --------------- | ------------------------------------------------------------------ |
| `vendor`        | Must be `kvirt` to select this role.                               |
| `kvm_uuid`      | Unique Redfish resource id of the VM (used as `resource_id`).      |
| `bmc_address`   | Address of the Redfish endpoint fronting the VMs (`host[:port]`).  |
| `bmc_user`      | Redfish username.                                                  |
| `bmc_password`  | Redfish password.                                                  |

Group / global variables consumed through the role defaults:

| Variable               | Description                                               | Default |
| ---------------------- | -------------------------------------------------------- | ------- |
| `discovery_iso_server` | Base URL where the discovery ISO is served.              | —       |
| `discovery_iso_name`   | Discovery ISO file name (joined to build `boot_iso_url`). | —       |
| `boot_iso_url`         | Full URL of the ISO to mount.                            | `{{ discovery_iso_server }}/{{ discovery_iso_name }}` |
| `bmc_validate_certs`   | Whether to validate the Redfish TLS certificate.         | `false` |

## Entry points (`tasks_from`)

| Task         | Purpose                                                                                     |
| ------------ | ------------------------------------------------------------------------------------------- |
| `iso.yml`    | Power off, set one-time boot to CD, eject any media, insert the discovery ISO, power on.     |
| `disk.yml`   | Power off, eject any media, set one-time boot to HDD, power on.                              |
| `eject.yml`  | Eject the mounted Virtual Media; on failure, look up and eject any blocking media.           |
| `power_off.yml` | Graceful shutdown and wait; force power off if the VM does not stop.                      |
| `restart.yml`   | Force-restart the VM.                                                                     |
| `exists.yml` | No-op probe used to confirm the vendor role resolves.                                        |

`iso.yml` and `disk.yml` are the entry points used by the `boot_iso` and
`boot_disk` roles respectively. The others are helpers you can include directly,
e.g.:

```yaml
- name: Restart kubevirt VM
  ansible.builtin.include_role:
    name: redhatci.ocp.vendors.kvirt
    tasks_from: restart.yml
  vars:
    target_host: "{{ inventory_hostname }}"
```

## Requirements

- `community.general` collection (provides `redfish_command` / `redfish_info`).
- A Redfish-capable front end for the OpenShift Virtualization VMs (for example
  a sushy-based emulator) reachable at `bmc_address`.

[redfish_command]: https://docs.ansible.com/ansible/latest/collections/community/general/redfish_command_module.html
[redfish_info]: https://docs.ansible.com/ansible/latest/collections/community/general/redfish_info_module.html
