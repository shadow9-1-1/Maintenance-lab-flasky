
pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timestamps()
    }

    environment {
        VENV = 'venv'
        SONARQUBE_SERVER = 'MySonar'
        IMAGE_NAME = 'maintenance-lab-flasky-app'
        SLACK_CHANNEL = 'C0CMZSB9VAR'
    }

    triggers {
        githubPush()
        cron('TZ=Africa/Cairo\nH 2 * * *')
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
                echo 'Code checkout completed'
            }
        }

        stage('Setup Python') {
            steps {
                sh '''
                    command -v python3 >/dev/null || {
                        echo 'Python is missing on the Jenkins agent. See ci/README.md.'
                        exit 1
                    }
                    python3 -m venv ${VENV}
                    . ${VENV}/bin/activate

                    python -m pip install --upgrade pip

                    python -m pip install -r requirements/ci.txt
                    python -m pip check
                '''
            }
        }

        stage('Static Analysis') {
            steps {
                sh '''
                    . ${VENV}/bin/activate

                    pylint app --exit-zero

                    bandit -r app -f json \
                        -o bandit-report.json --exit-zero
                '''
            }

            post {
                always {
                    archiveArtifacts(
                        artifacts: 'bandit-report.json',
                        allowEmptyArchive: true
                    )
                }
            }
        }

        stage('Unit Tests') {
            steps {
                sh '''
                    . ${VENV}/bin/activate

                    COVERAGE_FILE=.coverage \
                    python -m pytest --cov=app \
                        --cov-report=term \
                        --cov-report=xml \
                        --junitxml=pytest-report.xml
                '''
            }

            post {
                always {
                    junit(
                        testResults: 'pytest-report.xml',
                        allowEmptyResults: true
                    )

                    archiveArtifacts(
                        artifacts: 'coverage.xml,pytest-report.xml',
                        allowEmptyArchive: true
                    )
                }
            }
        }

        stage('SonarQube Analysis & Quality Gate') {
            options {
                timeout(time: 15, unit: 'MINUTES')
            }
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv("${SONARQUBE_SERVER}") {
                        // Poll from Jenkins: this local SonarQube installation
                        // rejects localhost/private-network webhook targets.
                        // Scanner exits nonzero if processing or the gate fails.
                        sh """
                            "${scannerHome}/bin/sonar-scanner" -Dsonar.qualitygate.wait=true -Dsonar.qualitygate.timeout=600
                        """
                    }
                }
            }
        }

        stage('Package Application') {
            steps {
                sh '''
                    docker info >/dev/null
                    docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} .
                    docker tag ${IMAGE_NAME}:${BUILD_NUMBER} ${IMAGE_NAME}:latest
                '''

                echo 'Docker image created successfully'
            }
        }

        stage('Deploy Demo') {
            steps {
                sh '''
                    if docker container inspect ${IMAGE_NAME} >/dev/null 2>&1; then
                        docker rm -f ${IMAGE_NAME}
                    fi

                    docker run -d \
                        --name ${IMAGE_NAME} \
                        -p 5000:5000 \
                        ${IMAGE_NAME}:${BUILD_NUMBER}
                '''

                echo 'Maintenance-lab-flasky-app container started'
            }
        }
    }

    post {

        always {
            script {
                try {
                    jiraSendBuildInfo()
                } catch (Exception e) {
                    echo "Jira reporting failed: ${e.message}"
                }
            }
        }

        success {
            slackSend(
                channel: env.SLACK_CHANNEL,
                color: 'good',
                message: """
SUCCESS: ${env.JOB_NAME}
Build: #${env.BUILD_NUMBER}
Result: SUCCESS
URL: ${env.BUILD_URL}
                """.stripIndent()
            )
        }

        failure {
            slackSend(
                channel: env.SLACK_CHANNEL,
                color: 'danger',
                message: """
FAILED: ${env.JOB_NAME}
Build: #${env.BUILD_NUMBER}
Result: FAILURE
URL: ${env.BUILD_URL}
                """.stripIndent()
            )
        }

        aborted {
            slackSend(
                channel: env.SLACK_CHANNEL,
                color: 'warning',
                message: "ABORTED: ${env.JOB_NAME} #${env.BUILD_NUMBER}"
            )
        }
    }
}
