# Ansible layer

Run from the `ansible` node (10.10.99.10), with the virtualenv active.

    cd ~/soho-capstone/ansible
    ansible-playbook site.yml -k --check --diff     # dry run, shows what would change
    ansible-playbook site.yml -k                    # apply
    ansible-playbook site.yml -k --tags firewall    # only the firewall rules

`-k` prompts for the pfSense admin password; passwords are never stored in the repo.

## Bootstrap (done by hand once, because Ansible reaches pfSense through it)
1. Install pfSense; assign WAN = vtnet0, LAN = vtnet1.99 (VLAN 99 on vtnet1), LAN 10.10.99.1/24.
2. Enable sshd (console option 14); `pkg -4 install -y python311 sudo`; set the admin password.

## Data
`group_vars/all.yml` holds the VLANs and addresses (Table 4.2); `group_vars/firewalls.yml` holds
the rule set R1 to R11 (Table 4.3). To add a VLAN, add one line to `vlans`.
