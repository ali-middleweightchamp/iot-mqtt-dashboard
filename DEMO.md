# Demo runbook (professor's Wi-Fi, no internet)

## A. At home / with internet (before the demo)
    open -a Docker; open -a Ollama
    cd ~/Desktop/Labs_Inha/pp/iot-mqtt-dashboard
    docker image inspect iot-base:latest >/dev/null && echo "base image ready"
    git status -sb            # must be clean and in sync with origin/main

## B. Connect to the professor's Wi-Fi, then
    cd ~/Desktop/Labs_Inha/pp/iot-mqtt-dashboard
    ./demo-offline.sh check   # broker OK?
    ./demo-offline.sh probe 30   # Task 1: topics, payloads (writes samples.json)
    ./demo-offline.sh run        # local dashboard: http://127.0.0.1:5002/  (5000 is used by student-grade-manager)

## C. Development workflow (agent, fully local: Ollama + local git mirror)
    ./run-agent.sh            # type the development prompt, answer y to publish
    # publish pushes to the local mirror (~/iot-local.git); the GitHub push fails offline - expected

## D. Jenkins offline job
    Open http://localhost:8081  ->  iot-mqtt-dashboard-offline  (admin / admin123)
    It polls ~/iot-local.git every 2 min; or press Build Now.
    Stages: Checkout, Base image, Syntax, Test, Build, Deploy, Verify  (Test/Build run with --network none)
    Deployed app: http://127.0.0.1:5001/

## E. Back online
    git push origin main      # GitHub job iot-mqtt-dashboard then builds automatically
