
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
                    python3 -m venv ${VENV}
                    . ${VENV}/bin/activate

                    python -m pip install --upgrade pip

                    pip install -r requirements.txt

                    pip install pylint bandit pytest pytest-cov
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
                    pytest --cov=app \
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

        stage('SonarQube Analysis') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv("${SONARQUBE_SERVER}") {
                        sh """
                            ${scannerHome}/bin/sonar-scanner
                        """
                    }
                }
            }
        }

        stage('Quality Gate') {
            steps {
                timeout(time: 10, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('Package Application') {
            steps {
                sh '''
                    docker build -t Maintenance-lab-flasky-app:${BUILD_NUMBER} .
                    docker tag Maintenance-lab-flasky-app:${BUILD_NUMBER} Maintenance-lab-flasky-app:latest
                '''

                echo 'Docker image created successfully'
            }
        }

        stage('Deploy Demo') {
            steps {
                sh '''
                    docker rm -f Maintenance-lab-flasky-app 2>/dev/null || true

                    docker run -d \
                        --name Maintenance-lab-flasky-app \
                        -p 5000:5000 \
                        Maintenance-lab-flasky-app:${BUILD_NUMBER}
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
                channel: '#jenkins-notify',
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
                channel: '#jenkins-notify',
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
                channel: '#jenkins-notify',
                color: 'warning',
                message: "ABORTED: ${env.JOB_NAME} #${env.BUILD_NUMBER}"
            )
        }
    }
}
