pipeline {
    agent any
    options { disableConcurrentBuilds(); skipDefaultCheckout() }
    triggers { pollSCM('H/2 * * * *') }
    environment {
        IMAGE_NAME = 'iot-mqtt-dashboard'
        CONTAINER_NAME = 'iot-dashboard'
        HOST_PORT = '5001'
    }
    stages {
        stage('Checkout') { steps { checkout scm } }
        stage('Base image') {
            // Built once (needs internet only the first time), then reused offline.
            steps {
                sh 'docker image inspect iot-base:latest >/dev/null 2>&1 || docker build -f Dockerfile.base -t iot-base:latest .'
            }
        }
        stage('Syntax') {
            steps {
                sh '''
                    docker run --rm --network none -v "$WORKSPACE:/app:ro" -w /app iot-base:latest \
                      sh -c 'PYTHONPYCACHEPREFIX=/tmp/pycache python -m py_compile *.py'
                '''
            }
        }
        stage('Test') {
            steps {
                sh '''
                    docker run --rm --network none -v "$WORKSPACE:/app:ro" -w /app iot-base:latest \
                      python -m pytest -v -p no:cacheprovider
                '''
            }
        }
        stage('Build') { steps { sh 'docker build --network none -t $IMAGE_NAME:$BUILD_NUMBER .' } }
        stage('Deploy') {
            steps {
                sh '''
                    docker rm -f $CONTAINER_NAME || true
                    docker run -d --name $CONTAINER_NAME --restart unless-stopped \
                      -p 127.0.0.1:$HOST_PORT:5000 $IMAGE_NAME:$BUILD_NUMBER
                '''
            }
        }
        stage('Verify') {
            steps {
                sh '''
                    sleep 3
                    curl --fail --retry 10 --retry-delay 2 --retry-all-errors \
                      --connect-timeout 5 --max-time 10 http://127.0.0.1:$HOST_PORT/
                '''
            }
        }
    }
    post {
        success { echo 'Application deployed successfully.' }
        failure { sh 'docker logs --tail 50 $CONTAINER_NAME || true' }
    }
}
