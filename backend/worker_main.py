import sys

from  service.worker import Worker

if len(sys.argv) < 2:
    print("❌ Błąd: Podaj ID workera! Np: python worker.py 0")
    sys.exit(1)

worker_id = sys.argv[1]
worker = Worker(worker_id)
worker.run()
