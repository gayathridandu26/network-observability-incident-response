# Verification and evidence

Run `python -m pytest -q` and `python demo_run.py` in this repository. A local test suite does not prove container deployment.

After upload, open Actions > Engineering and deployment verification > Run workflow (or open the automatic push run). Expand each step. Download the `lab-verification` artifact. A green run and `deployment-smoke.json` with status `passed` are evidence of Docker startup, HTTP verification, restart persistence, Prometheus scraping and alert lifecycle. Do not publish passing deployment claims if the run failed or the artifact is missing.

Local Docker: install and start Docker Desktop with Linux containers. Use a fresh stack with no existing lab database. Generate `.env` once using `python setup_env.py`; never upload that file. Start `docker compose --profile monitoring up -d --build` and run `python deployment_smoke.py`. Open the local API docs and Prometheus UI. Stop containers with `docker compose --profile "*" down`; add `-v` only to delete disposable lab database data.

The Docker tests use intentional synthetic lab changes, not employer equipment. Capture the GitHub Actions run URL, commit SHA, test logs and evidence JSON; review diagnostic logs for secrets before sharing. Update public claims only after the actual successful run.

For live routing evidence, run `docker compose --profile routing up -d --build router-a router-b` after the main deployment smoke test, then `python routing_smoke.py`. The script observes actual FRR BGP and OSPF sessions before, during and after stopping the second lab router. `routing-smoke.json` is produced only after both incident records close. The parser unit tests alone do not establish live FRR compatibility. No redundant-path traffic failover is asserted. References: https://docs.frrouting.org/en/stable-10.4/bgp.html and https://docs.frrouting.org/en/stable-10.4/ospfd.html.

## Authoring environment results
13 tests passed on Python 3.13.5, including separate-process loopback HTTP. Four YAML configuration files parsed successfully with PyYAML. Docker, Prometheus runtime, remote GitHub Actions and FRR runtime were unavailable here and are pending verification.
