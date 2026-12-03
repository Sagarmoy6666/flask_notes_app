// Same Jenkinsfile in both dev and prod branches.
// The branch name decides the agent, the title and the port.
def TARGET = (env.BRANCH_NAME == 'prod') ? 'prod' : 'dev'

pipeline {
    agent { label TARGET }

    environment {
        APP_TITLE = "Notes ${TARGET} app"                    // "Notes dev app" / "Notes prod app"
        HOST_PORT = "${TARGET == 'prod' ? '8082' : '8081'}"  // dev -> 8081, prod -> 8082
    }

    stages {
        stage('Checkout_code') {
            steps {
                checkout scm
                echo "Branch: ${env.BRANCH_NAME} -> ${TARGET} agent, title: ${APP_TITLE}, port: ${HOST_PORT}"
            }
        }

        stage('Build_Image') {
            steps {
                sh 'docker build -t notes-app:${BUILD_NUMBER} .'
            }
        }

        stage('Test') {
            steps {
                sh '''
                  docker run --rm -v "$WORKSPACE/tests":/app/tests:ro \
                    notes-app:${BUILD_NUMBER} pytest -v -p no:cacheprovider tests/
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                  docker rm -f notes-app || true
                  docker run -d --name notes-app --restart unless-stopped \
                    -p $HOST_PORT:5000 -v notes-data:/app/data \
                    -e APP_TITLE="$APP_TITLE" \
                    notes-app:${BUILD_NUMBER}
                '''
            }
        }

        stage('Health_Check') {
            steps {
                sh '''
                  for i in $(seq 1 10); do
                    curl -fs http://localhost:$HOST_PORT/health && exit 0
                    echo "Waiting for app... attempt $i"; sleep 3
                  done
                  echo "App did not become healthy"
                  exit 1
                '''
            }
        }
    }

    post {
        success {
            echo "SUCCESS: '${APP_TITLE}' build #${BUILD_NUMBER} deployed on the ${TARGET} agent, port ${HOST_PORT}"
        }
        failure {
            echo "FAILED: ${env.BRANCH_NAME} build #${BUILD_NUMBER}"
            sh 'docker logs --tail 50 notes-app || true'
        }
    }
}
