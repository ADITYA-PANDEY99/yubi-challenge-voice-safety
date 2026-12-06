.PHONY: run test benchmark docker-run

run:
	python -m src.cli --calls 10000

test:
	python -m unittest discover -s tests -p "test_*.py" -v

benchmark:
	python -m src.benchmark --calls 20000

docker-run:
	docker build -t yubi-voice-verifier .
	docker run --rm yubi-voice-verifier
