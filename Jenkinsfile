// CI/CD pipeline: lint -> unit teszt -> image build -> push -> deploy -> füstteszt
// Indítás: a Gitea push webhookja (git/notifyCommit) automatikusan elindítja.
pipeline {
    agent any

    options {
        timestamps()
        skipDefaultCheckout()   // a checkout saját, látható stage-ben fut
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 20, unit: 'MINUTES')
    }

    triggers {
        // Üres ütemezés: nincs időzített lekérdezés, csak a webhook indít buildet.
        pollSCM('')
    }

    environment {
        REGISTRY     = 'localhost:5050'
        IMAGE        = "${REGISTRY}/rendeles-app"
        COMPOSE_FILE = 'deploy/docker-compose.prod.yml'
        PROD_URL     = 'http://rendeles-prod:5000'
    }

    stages {
        stage('Checkout') {
            steps {
                script {
                    def scmVars = checkout scm
                    env.GIT_COMMIT = scmVars.GIT_COMMIT
                    def sha = sh(returnStdout: true, script: 'git rev-parse --short HEAD').trim()
                    env.IMAGE_TAG = "${env.BUILD_NUMBER}-${sha}"
                    currentBuild.displayName = "#${env.BUILD_NUMBER} (${sha})"
                }
                echo "Build verzió: ${env.IMAGE_TAG}"
            }
        }

        stage('Lint') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --quiet -r requirements-dev.txt
                    flake8 app tests wsgi.py deploy/smoke_test.py
                '''
            }
        }

        stage('Unit tesztek') {
            steps {
                sh '''
                    . .venv/bin/activate
                    mkdir -p reports
                    pytest --junitxml=reports/junit.xml
                '''
            }
            post {
                always { junit 'reports/junit.xml' }
            }
        }

        stage('Build (Docker image)') {
            steps {
                sh '''
                    docker build \
                        --build-arg APP_VERSION="$IMAGE_TAG" \
                        --label "org.opencontainers.image.revision=$GIT_COMMIT" \
                        -t "$IMAGE:$IMAGE_TAG" -t "$IMAGE:latest" .
                '''
            }
        }

        stage('Publish (registry)') {
            steps {
                sh '''
                    docker push "$IMAGE:$IMAGE_TAG"
                    docker push "$IMAGE:latest"
                '''
            }
        }

        stage('Deploy') {
            steps {
                script {
                    // Az éppen futó verzió megjegyzése a visszaállításhoz.
                    env.PREV_TAG = sh(returnStdout: true, script: '''
                        docker inspect -f '{{.Config.Image}}' rendeles-prod 2>/dev/null \
                            | sed 's/.*://' || true
                    ''').trim()
                    echo "Előző verzió: ${env.PREV_TAG ?: '(nincs)'}"
                }
                sh '''
                    docker compose -f "$COMPOSE_FILE" pull
                    docker compose -f "$COMPOSE_FILE" up -d --wait --wait-timeout 90
                '''
            }
        }

        stage('Füstteszt (DoD)') {
            steps {
                script {
                    try {
                        sh 'python3 deploy/smoke_test.py "$PROD_URL" "$IMAGE_TAG"'
                    } catch (err) {
                        if (env.PREV_TAG) {
                            echo "Füstteszt hibás -> visszaállás: ${env.PREV_TAG}"
                            sh 'IMAGE_TAG="$PREV_TAG" docker compose -f "$COMPOSE_FILE" up -d --wait'
                        }
                        throw err
                    }
                }
            }
        }
    }

    post {
        success {
            echo "SIKER: ${env.IMAGE_TAG} fut -> http://localhost:8000"
        }
        failure {
            echo 'HIBA: a pipeline megszakadt, a hibás build nem került élesítésre.'
        }
        always {
            sh 'docker image prune -f || true'
        }
    }
}
