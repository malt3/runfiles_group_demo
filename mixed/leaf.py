from humanize import intword

from mixed.shared import greeting

print(f"{greeting()} from the Python leaf ({intword(1000000)})")
