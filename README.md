# Observability Infrastructure

Initial scaffold for deploying an observability stack with Ansible:
- Grafana
- Loki
- Tempo
- VictoriaMetrics

## Structure

- `site.yml` - main playbook
- `roles/docker_base` - installs and enables Docker
- `roles/docker_network` - creates shared Docker network
- `roles/grafana` - deploys Grafana container
- `roles/loki` - deploys Loki container
- `roles/tempo` - deploys Tempo container
- `roles/victoria` - deploys VictoriaMetrics container
- `inventory/group_vars/test.yml` - variables for `test` environment
- `inventory/group_vars/prod.yml` - variables for `prod` environment
- `.github/workflows/deploy.yml` - GitHub Action for manual deployments
- `.pre-commit-config.yaml` - hooks for secret and sensitive-data checks

## Environment model

- Hosts are not stored in repository.
- Hosts are passed via environment-specific GitHub secrets:
  - `TEST_HOSTS_JSON`
  - `PROD_HOSTS_JSON`
- SSH credentials are passed only via GitHub secrets:
  - `ANSIBLE_SSH_PRIVATE_KEY`
  - `ANSIBLE_REMOTE_USER`

## GitHub Secrets

Create secrets in GitHub Environments (`test` and `prod`).

Required:
- `TEST_HOSTS_JSON` - JSON array of hosts for `test` environment.
- `PROD_HOSTS_JSON` - JSON array of hosts for `prod` environment.
- `ANSIBLE_SSH_PRIVATE_KEY` - private SSH key for target hosts.
- `ANSIBLE_REMOTE_USER` - SSH user used by Ansible.

Optional (recommended in many setups):
- `GRAFANA_ADMIN_PASSWORD` - Grafana admin password override (default is placeholder).
- `ANSIBLE_BECOME_PASSWORD` - if hosts require `sudo` password.
- `ANSIBLE_SSH_PORT` - if SSH is not on default port `22`.
- `ANSIBLE_SSH_COMMON_ARGS` - custom SSH args (for bastion/proxy/jump host).

Notes:
- Keep real IPs, DNS names, and credentials only in secrets, never in git.
- `TEST_HOSTS_JSON` and `PROD_HOSTS_JSON` can contain host-specific vars.

Example JSON for hosts secret:

```json
[
  "host-test-1",
  {"name": "host-test-2", "vars": {"observability_stack_targets": ["grafana", "loki"]}}
]
```

This allows running all services on one host or splitting them across several hosts.

Example host vars for partial deployment:

```json
[
  {"name": "host-observability-a", "vars": {"observability_stack_targets": ["grafana", "loki"]}},
  {"name": "host-observability-b", "vars": {"observability_stack_targets": ["tempo", "victoria"]}}
]
```

All containers join the same Docker network: `observasbility`.

## Service Configuration Templates

Each service has its own Jinja template rendered on target host:
- `roles/grafana/templates/datasources.yml.j2`
- `roles/loki/templates/loki-config.yml.j2`
- `roles/tempo/templates/tempo.yml.j2`
- `roles/victoria/templates/prometheus.yml.j2`

Internal connectivity is configured by container DNS names in shared network:
- Grafana -> `http://loki:3100`, `http://tempo:3200`, `http://victoria:8428`
- VictoriaMetrics self-scrape target -> `victoria:8428`

## Deployment

1. Open GitHub Actions.
2. Run `Deploy Observability`.
3. Select `test` or `prod`.
4. Optional: set `host_limit` to deploy only to one host (or host pattern).
5. Optional: set `run_tags` to execute only selected roles.
6. Workflow starts a Docker container (`python:3.12-slim`) and performs all deploy steps inside it.
7. Container renders inventory from secret and runs `ansible-playbook`.

Available tags in `site.yml`:
- `docker` / `base`
- `network`
- `grafana`
- `loki`
- `tempo`
- `victoria`

Examples:

```bash
ansible-playbook -i inventory/hosts.yml --limit host-test-1 --tags grafana site.yml
ansible-playbook -i inventory/hosts.yml --limit host-prod-2 --tags network,loki site.yml
```

## Security baseline

- No real IPs, DNS names, or credentials are committed.
- Pre-commit includes:
  - `detect-secrets`
  - private key checks
  - custom `scripts/security_scan.py` for IP/DNS/password patterns

Local setup:

```bash
python3 -m pip install pre-commit
pre-commit install
pre-commit run --all-files
```
