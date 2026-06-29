import sys

try:
    import pyfiglet
    art = pyfiglet.figlet_format("BRINEAJAY", font="standard")
    print(art)
except ImportError:
    print(r"""
   ____  ____  ___ _   _ _____    _       _   _ __   __
  | __ )|  _ \|_ _| \ | | ____|  / \     | | / \\ \ / /
  |  _ \| |_) || ||  \| |  _|   / _ \ _  | |/ _ \\ V / 
  | |_) |  _ < | || |\  | |___ / ___ \ |_| / ___ \| |  
  |____/|_| \_\___|_| \_|_____/_/   \_\___/_/   \_\_|  
    """)
