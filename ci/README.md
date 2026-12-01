# Jenkins lab setup

Build #1 stopped at `python3: not found`: Python installed on Windows is
not available inside `jenkins/jenkins:lts`. Later stages were skipped.
Use the Jenkins image in this directory so Python, venv, the Docker CLI,
and Buildx survive container recreation.

## Existing Docker Desktop installation

The compose file deliberately requires the existing Jenkins home volume.
Do not create a new empty volume: it would hide your jobs and credentials.
The Docker socket mount lets this trusted lab pipeline build and run demo
containers on Docker Desktop. Only trusted jobs should run on this controller.

From the repository root in PowerShell, before replacing an old container:
If `jenkins-lts-before-ci-fix` already exists, the replacement has already been
performed; skip this block and proceed to the pipeline instructions.

```powershell
if ((docker ps -a --format '{{.Names}}') -contains 'jenkins-lts-before-ci-fix') {
    throw 'Backup already exists; check the current deployment before replacing it again.'
}
$jenkinsInfo = (docker inspect jenkins-lts | ConvertFrom-Json)[0]
$env:JENKINS_HOME_VOLUME = ($jenkinsInfo.Mounts | Where-Object Destination -eq '/var/jenkins_home').Name
docker compose -f ci/compose.yml build
# Wait for active Jenkins jobs to finish before these commands.
docker stop jenkins-lts
docker rename jenkins-lts jenkins-lts-before-ci-fix
docker compose -f ci/compose.yml up -d --no-build
docker exec jenkins-lts python3 --version
docker exec jenkins-lts docker info
```

The old container remains stopped for rollback. Both use the same data volume;
never run both at once. For rollback, stop the new container, rename it, rename
`jenkins-lts-before-ci-fix` back to `jenkins-lts`, and start it.

## Pipeline and integrations

- Commit and push the changed files to the branch Jenkins checks out (`master`
  in this lab), then use **Build Now**. Local changes alone are not fetched by
  a Pipeline from SCM job.
- In **Manage Jenkins > System > SonarQube servers**, keep the name `MySonar`
  and use `http://host.docker.internal:9000` when SonarQube runs on Windows.
  `http://sonarqube:9000` only works if that hostname exists on Jenkins' network.
  Keep the existing SonarQube credentials and `SonarScanner` tool installation.
- This SonarQube version rejects localhost/private-network webhook targets.
  The combined **SonarQube Analysis & Quality Gate** stage therefore uses
  `sonar.qualitygate.wait=true` and `sonar.qualitygate.timeout=600`. The scanner
  polls SonarQube for up to ten minutes after uploading the analysis and fails
  if processing fails, the gate fails, or the wait expires. The complete stage
  has a fifteen-minute limit. No webhook is required; do not add a separate
  `waitForQualityGate` step, which would wait for the blocked callback again.
  This change takes effect in a new build after committing and pushing it.
- If `C:\sonarqube\logs\ce.log` reports `disk usage exceeded flood-stage
  watermark`, SonarQube could not finish processing the analysis. Free space
  on the drive holding `C:\sonarqube\data` until usage falls below the high
  watermark (normally 90%), allow Elasticsearch to remove its read-only
  block, and submit a new analysis. Do not disable disk thresholds or delete
  SonarQube's database to make the pipeline pass.
- Slack reported `channel_not_found` for `#jenkins-notify`. `SLACK_CHANNEL` in
  `Jenkinsfile` now uses the supplied channel ID `C0CMZSB9VAR` in the
  `shadow-lur4097` workspace. Ensure the configured Slack bot belongs to that
  workspace and is invited to that channel. No test notification was sent.

## Dependency compatibility and local checks

`requirements/ci.txt` supplies tests and analysis tools; `requirements/demo.txt`
supplies the demo server. Both share `ci-runtime.txt`, a compatibility set for
the book's legacy Flask/SQLAlchemy/token APIs on Python 3.13. This preserves the
historical book requirement files; it is not a complete framework/security
modernization. Do not replace individual pins with latest versions without
migrating those APIs and running the tests.

```sh
python3 -m venv venv
. venv/bin/activate
python -m pip install -r requirements/ci.txt
python -m pip check
python -m pytest --cov=app --cov-report=xml --junitxml=pytest-report.xml
```

The Selenium test skips when Chrome/ChromeDriver are absent. Pylint and Bandit
remain report-only as in the original pipeline; SonarQube's quality gate is
still enforced. `SERVER_NAME` is optional for local tests and the demo.
Shell scripts use LF line endings even on Windows. The demo starts with SQLite
inside its container and is disposable; configure external persistent storage
before relying on its data across deployments.
