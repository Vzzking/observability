# Observability Infrastructure

Initial scaffold for deploying an observability stack with Ansible:
- Grafana
- Loki
- Tempo
- VictoriaMetrics

## Structure

- `site.yml` - main playbook
- `roles/observability_stack` - role that deploys docker-compose stack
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

Example JSON for hosts secret:

```json
[
  "host-test-1",
  {"name": "host-test-2", "vars": {"observability_stack_targets": ["grafana", "loki"]}}
]
```

This allows running all services on one host or splitting them across several hosts.

## Deployment

1. Open GitHub Actions.
2. Run `Deploy Observability`.
3. Select `test` or `prod`.
4. Workflow renders inventory from secret and runs `ansible-playbook`.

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
