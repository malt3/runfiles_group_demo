import subprocess

from mixed.shared import greeting

print(f"{greeting()} from the Python root", flush=True)
subprocess.run(["mixed/relay"], check=True)
