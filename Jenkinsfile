pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 15, unit: 'MINUTES')
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install') {
            steps {
                sh '''
                    python3 -m venv .ci-venv
                    .ci-venv/bin/pip install --upgrade pip
                    .ci-venv/bin/pip install \
                        flask \
                        flask-sqlalchemy \
                        flask-migrate \
                        flask-login \
                        flask-mail \
                        flask-moment \
                        flask-babel \
                        flask-wtf \
                        flask-httpauth \
                        email-validator \
                        pyjwt \
                        python-dotenv \
                        requests \
                        elasticsearch \
                        langdetect \
                        redis \
                        rq \
                        pytest \
                        pysonar
                '''
            }
        }

        stage('Test') {
            steps {
                sh '.ci-venv/bin/python -m pytest -q tests.py'
            }
        }

        stage('SonarQube Analysis') {
            steps {
                withCredentials([
                    string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')
                ]) {
                    sh '''
                        .ci-venv/bin/pysonar \
                          --sonar-host-url=http://sonarqube:9000 \
                          --token="$SONAR_TOKEN" \
                          --sonar-project-key=microblog \
                          -Dsonar.sources=app,migrations \
                          -Dsonar.tests=tests.py
                    '''
                }
            }
        }

        stage('Quality Gate') {
            steps {
                script {
                    withCredentials([
                        string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')
                    ]) {
                        def gateResult = sh(
                            returnStatus: true,
                            script: '''
                                set -eu

                                report_task_file=.scannerwork/report-task.txt
                                test -s "$report_task_file"
                                ce_task_url="$(sed -n 's/^ceTaskUrl=//p' "$report_task_file" | head -n 1)"
                                test -n "$ce_task_url"

                                deadline=$(($(date +%s) + 120))
                                task_status=IN_PROGRESS
                                analysis_id=

                                while [ "$(date +%s)" -lt "$deadline" ]; do
                                    task_json="$(curl -fsS -u "$SONAR_TOKEN:" "$ce_task_url")"
                                    task_status="$(printf '%s' "$task_json" | python3 -c \
                                        'import json, sys; print(json.load(sys.stdin).get("task", {}).get("status", "UNKNOWN"))')"
                                    analysis_id="$(printf '%s' "$task_json" | python3 -c \
                                        'import json, sys; print(json.load(sys.stdin).get("task", {}).get("analysisId", ""))')"

                                    case "$task_status" in
                                        SUCCESS)
                                            break
                                            ;;
                                        FAILED|CANCELED)
                                            echo "SonarQube compute task status: $task_status"
                                            exit 1
                                            ;;
                                    esac
                                    sleep 5
                                done

                                if [ "$task_status" != SUCCESS ]; then
                                    echo "Timed out waiting for SonarQube compute task: $task_status"
                                    exit 1
                                fi
                                test -n "$analysis_id"

                                project_json="$(curl -fsS -u "$SONAR_TOKEN:" \
                                    "http://sonarqube:9000/api/qualitygates/project_status?analysisId=$analysis_id")"
                                printf '%s' "$project_json" | python3 -c '
import json
import sys

data = json.load(sys.stdin)
project_status = data.get("projectStatus", {})
status = project_status.get("status", "UNKNOWN")
print(f"SonarQube quality gate status: {status}")
if status != "OK":
    for condition in project_status.get("conditions", []):
        print("{}: status={}, actual={}, error={}".format(
            condition.get("metricKey", "unknown"),
            condition.get("status", "unknown"),
            condition.get("actualValue", ""),
            condition.get("errorThreshold", "")
        ))
    sys.exit(1)
'
                            '''
                        )
                        if (gateResult != 0) {
                            error('SonarQube quality gate failed')
                        }
                    }
                }
            }
        }
    }
}
