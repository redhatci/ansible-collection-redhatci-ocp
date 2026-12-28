%global org redhatci
%global repo ansible-collection-redhatci-ocp
%global forgeurl https://github.com/%{org}/%{repo}

Name:           %{repo}
Version:        7.2.EPOCH
Release:        VERS%{?dist}
Summary:        Red Hat OCP CI Collection for Ansible

License:        GPL-2.0-or-later and Apache-2.0
URL:            %{forgeurl}
Source0:        %{name}-%{version}.tar.gz

BuildRequires:  ansible-packaging
BuildArch:      noarch

# TODO: reorganize `%requires` handling by combining hard-coded and dynamic rendering, should be fixed by #608

Requires: ansible-collection-ansible-posix
Requires: ansible-collection-ansible-utils
Requires: ansible-collection-community-crypto
Requires: ansible-collection-community-general
Requires: ansible-collection-community-libvirt
Requires: ansible-collection-containers-podman
Requires: ansible-collection-kubernetes-core
Requires: git
Requires: jq
Requires: podman
Requires: python3-jmespath
Requires: python3-kubernetes
Requires: python3-netaddr
Requires: python3-pyyaml
Requires: skopeo
Conflicts: dci-openshift-agent < 1.1.0

%description
%{summary}.


%prep
%autosetup -c %{name}-%{version}
find -type f ! -executable -name '*.py' -print -exec sed -i -e '1{\@^#!.*@d}' '{}' +


%build
%ansible_collection_build


%install
%ansible_collection_install


%files -f %{ansible_collection_filelist}
%doc README.md


%changelog
* Tue Dec 29 2026 Coding Agent <dcibot@redhat.com> - 7.2.EPOCH-VERS
- cluster_compare: fall back to the main reference branch when the release branch is missing
- [Coding Agent|https://ai-assist-org.github.io/ai-assist/]
* Sun Dec 20 2026 Coding Agent <dcibot@redhat.com> - 7.1.EPOCH-VERS
- cluster_compare: support kube-compare reference overrides via -p/--overrides
- New version with verify_tests tolerated failures support

* Fri Dec 18 2026 Beto Rdz <josearod@redhat.com> - 7.1.EPOCH-VERS
- acm_setup: Allow raising ironic timeout

* Thu Dec 10 2026 Rajesh Chiluveru <rchiluve@redhat.com> - 7.0.EPOCH-VERS
- image_based_upgrade: drive the Lifecycle Agent directly and trim the role
  variables

* Thu Dec 3 2026 Rajesh Chiluveru <rchiluve@redhat.com> - 6.12.EPOCH-VERS
- Add image_based_upgrade role for IBU of a ZTP-deployed SNO

* Tue Nov 24 2026 Frederic Lepied <flepied@redhat.com> - 6.11.EPOCH-VERS
- eco_gotests: add eco_gotests_image_version and honor local path builds

* Thu Nov 19 2026 Rajesh Chiluveru <rchiluve@redhat.com> - 6.10.EPOCH-VERS
- Add generate_seed_image role for IBI/IBU seed generation

* Thu Oct 29 2026 Frederic Lepied <flepied@redhat.com> - 6.9.EPOCH-VERS
- Extend node_info role to collect live BIOS settings via Redfish

* Tue Oct 20 2026 Frederic Lepied <flepied@redhat.com> - 6.8.EPOCH-VERS
- Extend node_info role to collect BMC firmware version out-of-band via Redfish
- Discover node_info BMC address and credentials from BareMetalHost resources

* Mon Oct 19 2026 Ramon Perez <raperez@redhat.com> - 6.7.EPOCH-VERS
- Refactor tnf references and move to certsuite

* Mon Oct  5 2026 Frederic Lepied <flepied@redhat.com> - 6.6.EPOCH-VERS
- Add cluster_info role to gather cluster configuration facts

* Tue Sep 30 2026 Tony Garcia <tonyg@redhat.com> - 6.5.EPOCH-VERS
- Add ocp_tools role

* Mon Sep 21 2026 Beto Rdz <josearod@redhat.com> - 6.4.EPOCH-VERS
- Dropped support for custom egress network policies for assisted services

* Wed Sep  9 2026 Beto Rdz <josearod@redhat.com> - 6.3.EPOCH-VERS
- Resolve must-gather images from CSV annotations; omit unresolved hints

* Fri Aug 21 2026 Tony Garcia <tonyg@redhat.com> - 6.2.EPOCH-VERS
- Default ArgoCD to operator-managed ClusterRole, require explicit AppProject

* Mon Aug 17 2026 Ramon Perez <raperez@redhat.com> - 6.1.EPOCH-VERS
- Include Two-Node with Fencing (TNF) OCP support in generate_manifests and installer roles

* Sat Aug 15 2026 Frederic Lepied <flepied@redhat.com> - 6.1.EPOCH-VERS
- Add SSH console support for Dell iDRAC and HP iLO in conserver role

* Fri Aug 14 2026 Tony Garcia <tonyg@redhat.com> - 6.0.EPOCH-VERS
- Remove setup_gitea role, superseded by forgejo_setup

* Wed Aug 13 2026 Frederic Lepied <flepied@redhat.com> - 5.0.EPOCH-VERS
- Remove monitor_agent_based_installer role (monitoring moved to dci-openshift-agent)

* Tue Aug 12 2026 Frederic Lepied <flepied@redhat.com> - 4.3.EPOCH-VERS
- Add resolve_must_gather_images role and filter plugin

* Wed Aug  5 2026 Beto Rdz <josearod@redhat.com> - 4.2.EPOCH-VERS
- Add image source generation capabilities to mirror_images role

* Mon Aug  3 2026 Tony Garcia <tonyg@redhat.com> - 4.1.EPOCH-VERS
- Remove DCI component creation from preflight role

* Thu Jul 30 2026 Beto Rdz <josearod@redhat.com> - 4.0.EPOCH-VERS
- Non-backward compatible changes to the image sources plays in acm utils

* Fri Jun 19 2026 Frederic Lepied <flepied@redhat.com> - 3.6.EPOCH-VERS
- Add generic test runner for eco_gotests role

* Thu Jun 12 2026 Frederic Lepied <flepied@redhat.com> - 3.5.EPOCH-VERS
- Add cleanup_namespace role and cleanup_stuck_resources module

* Thu Jun  5 2026 Frederic Lepied <flepied@redhat.com> - 3.4.EPOCH-VERS
- Add cmdline_to_json filter plugin

* Tue Jun  2 2026 Tony Garcia <tonyg@redhat.com> - 3.3.EPOCH-VERS
- Add find_available_port module

* Tue May 21 2026 Tony Garcia <tonyg@redhat.com> - 3.2.EPOCH-VERS
- Add kubevirt_redfish role

* Mon May 11 2026 Tony Garcia <tonyg@redhat.com> - 3.1.EPOCH-VERS
- Move functionality from acm_setup to acm.utils

* Tue May  5 2026 Beto Rdz  <josearod@redhat.com> - 3.0.EPOCH-VERS
- Renamed imageset_mirroring to oci_mirror

* Fri May  1 2026 Tony Garcia <tonyg@redhat.com> - 2.22.EPOCH-VERS
- Version bump due to changes in acm_setup

* Thu Mar 5 2026 Beto Rdz <josearod@redhat.com> - 2.21.EPOCH-VERS
- Use oc-mirror in mirror_ocp_release

* Thu Feb  5 2026 Frederic Lepied <flepied@redhat.com> - 2.20.EPOCH-VERS
- Add node_info role

* Wed Jan 21 2026 Beto Rdz <josearod@redhat.com> - 2.19.EPOCH-VERS
- Version bump for override ICS - generate_manifests

* Tue Jan 20 2026 Beto Rdz <josearod@redhat.com> - 2.18.EPOCH-VERS
- Version bump for extra flags - mirror_ocp_release

* Thu Jan 15 2026 Tony Garcia <tonyg@redhat.com> - 2.17.EPOCH-VERS
- Version bump for role updates - metallb_setup

* Tue Dec  2 2025 Tony Garcia <tonyg@redhat.com> - 2.16.EPOCH-VERS
- Add forgejo_config role

* Thu Nov 13 2025 Tony Garcia <tonyg@redhat.com> - 2.15.EPOCH-VERS
- Add forgejo_setup role

* Wed Nov 12 2025 Manuel Rodriguez <manrodri@redhat.com> - 2.14.EPOCH-VERS
- Add new role setup_lvms

* Thu Nov  6 2025 Beto Rdz  <josearod@redhat.com> - 2.13.EPOCH-VERS
- Version bump for new role - imageset_mirroring

* Mon Nov 03 2025 Pierre Blanc <pierre@redhat.com> - 2.12.EPOCH-VERS
- Add eco-gotest role

* Thu Oct 23 2025 Tony Garcia <tonyg@redhat.com> - 2.11.EPOCH-VERS
- Version bump for role updates - acm.utils

* Fri Sep 19 2025 Tony Garcia <tonyg@redhat.com> - 2.10.EPOCH-VERS
- Add redact filter plugin

* Fri Jul 25 2025 Tony Garcia <tonyg@redhat.com> - 2.9.EPOCH-VERS
- Add new role argocd_config

* Wed Jul 23 2025 Frederic Lepied <flepied@redhat.com> 2.8.EPOCH-VERS
- New role commit_changes

* Fri Jul 11 2025 Beto Rdz <josearod@redhat.com> - 2.7.EPOCH-VERS
- Changes in deploy_cr

* Fri Jul 4 2025 Beto Rdz <josearod@redhat.com> - 2.6.EPOCH-VERS
- New role setup_gitops

* Mon May 26 2025 Frederic Lepied <flepied@redhat.com> - 2.5.EPOCH-VERS
- New role copy_and_render

* Tue May 20 2025 Tony Garcia <tonyg@redhat.com> - 2.4.EPOCH-VERS
- Version bump for role updates - acm.utils

* Wed May 14 2025 Tony Garcia <tonyg@redhat.com> - 2.3.EPOCH-VERS
- Version bump for role updates - acm.utils

* Thu Apr 10 2025 Tony Garcia <tonyg@redhat.com> - 2.2.EPOCH-VERS
- Version bump for role updates - acm.utils

* Thu Apr  3 2025 Tony Garcia <tonyg@redhat.com> - 2.1.EPOCH-VERS
- Version bump for role updates - acm.utils

* Mon Feb 24 2025 Tony Garcia <tonyg@redhat.com> - 2.0.EPOCH-VERS
- Removal of deprecated roles

* Mon Feb 10 2025 Tony Garcia <tonyg@redhat.com> - 1.3.EPOCH-VERS
- Version bump for olm_operator role updates

* Tue Jan 28 2025 Beto Rdz <josearod@redhat.com> - 1.2.EPOCH-VERS
- Move vendor Eject task to a separated file

* Mon Jan 27 2025 Ramon Perez <raperez@redhat.com> - 1.1.EPOCH-VERS
- Version bump for updated monitor_agent_based_installer role

* Tue Jan 21 2025 Tony Garcia <tonyg@redhat.com> - 1.0.EPOCH-VERS
- Removes community.kubernetes collection as dependency

* Fri Jan 17 2025 Ramon Perez <raperez@redhat.com> - 0.27.EPOCH-VERS
- Version bump for updated generate_agent_iso role

* Fri Jan 10 2025 Beto Rdz <joserod@redhat.com> - 0.26.EPOCH-VERS
- Add cluster_compare role

* Wed Jan  8 2025 Tony Garcia <tonyg@redhat.com> - 0.25.EPOCH-VERS
- Introduce kubernetes.core collection as a dependency package

* Tue Jan  7 2025 Tony Garcia <tonyg@redhat.com> - 0.24.EPOCH-VERS
- Version bump for setup_gitea role updates

* Wed Oct 16 2024 Tony Garcia <tonyg@redhat.com> - 0.23.EPOCH-VERS
- Repurpose oc_setup role, into ocp_add_users role

* Tue Oct  8 2024 Tony Garcia <tonyg@redhat.com> - 0.22.EPOCH-VERS
- Add etcd_data role

* Fri Sep 27 2024 Tony Garcia <tonyg@redhat.com> - 0.21.EPOCH-VERS
- Version bump for ocp_setup role updates

* Thu Sep 12 2024 Manuel Rodriguez <manrodri@redhat.com> - 0.20.EPOCH-VERS
- Version bump for installer and node_prep roles updates

* Mon Sep  9 2024 Ramon Perez <raperez@redhat.com> - 0.19.EPOCH-VERS
- Removed cnf_cert deprecated role

* Sat Sep  7 2024 Tony Garcia <tonyg@redhat.com> - 0.18.EPOCH-VERS
- New version with fix to catalog_source role

* Fri Sep  6 2024 Ramon Perez <raperez@redhat.com> - 0.17.EPOCH-VERS
- Version bump for example_cnf_deploy role

* Wed Aug 28 2024 Tatiana Krishtop <tkrishto@redhat.com> - 0.16.EPOCH-VERS
- Limit max OCP version in operator annotations by deprecated API check

* Wed Jul 31 2024 Tony Garcia <tonyg@redhat.com> - 0.15.EPOCH-VERS
- Version bump for mirror_images role

* Fri Jul 26 2024 Tony Garcia <tonyg@redhat.com> - 0.14.EPOCH-VERS
- Version bump due to efi_boot_mgr role

* Fri Jul 26 2024 Ramon Perez <raperez@redhat.com> - 0.13.EPOCH-VERS
- Version bump due to deprecation of cnf_cert role, moving in favour of
  k8s_best_practices_certsuite role

* Wed Jul 10 2024 Ramon Perez <raperez@redhat.com> - 0.12.EPOCH-VERS
- Version bump due to create_vms and setup_sushy_tools roles

* Fri Jun 14 2024 Tony Garcia <tonyg@redhat.com> - 0.11.EPOCH-VERS
- Version bump due to mirror_ocp_release role

* Thu May  9 2024 Tony Garcia <tonyg@redhat.com> - 0.10.EPOCH-VERS
- Version bump in the collection due to baremetal installer 4.16+

* Tue Apr 30 2024 Beto Rodriguez <josearod@redhat.com> - 0.9.EPOCH-VERS
- Dependency for acm_* roles

* Wed Mar 20 2024 Jorge A Gallegos <jgallego@redhat.com> - 0.5.EPOCH-VERS
- Adding community.crypto dependency

* Mon Feb 12 2024 Tony Garcia <tonyg@redhat.com> - 0.4.EPOCH-VERS
- Add requirements

* Tue Nov 21 2023 Frederic Lepied <flepied@redhat.com> 0.3.EPOCH-VERS
- force a rebuild with a higher Y

* Tue Nov 21 2023 Frederic Lepied <flepied@redhat.com> 0.2.EPOCH-VERS
- switch to a versioning based on the UNIX epoch to be in sync with
  the versionning for Ansible Galaxy.

* Mon Oct 16 2023 Tony Garcia <tonyg@redhat.com> - 0.2.0-1
- To be consumed by agents

* Mon Oct 16 2023 Jorge A Gallegos <jgallego@redhat.com> - 0.1.1-4
- rebuilt

* Wed Oct 11 2023 Jorge A Gallegos <jgallego@redhat.com> - 0.1.1-3
- rebuilt

* Fri Oct 06 2023 Jorge A Gallegos <jgallego@redhat.com> - 0.1.1-2
- rebuilt

* Fri Oct 06 2023 Jorge A Gallegos <jgallego@redhat.com> - 0.1.1-1
- Force-pushed build to start from a clean slate

* Tue Jul 18 2023 Jorge Gallegos <jgallego@redhat.com> - 0.1.0-1
- Initial RPM Spec
