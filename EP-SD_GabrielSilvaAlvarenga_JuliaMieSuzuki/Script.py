import subprocess

# Lista de comandos para cada arquivo
commands = [
    "python S2H.py 127.0.0.1:5001 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\1.txt values1.txt",
    "python S2H.py 127.0.0.1:5002 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\2.txt values2.txt",
    "python S2H.py 127.0.0.1:5003 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\3.txt values3.txt",
    "python S2H.py 127.0.0.1:5004 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\4.txt values4.txt",
    "python S2H.py 127.0.0.1:5005 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\5.txt values5.txt",
    "python S2H.py 127.0.0.1:5006 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\6.txt values6.txt",
    "python S2H.py 127.0.0.1:5007 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\7.txt values7.txt",
    "python S2H.py 127.0.0.1:5008 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\8.txt values8.txt",
    "python S2H.py 127.0.0.1:5009 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\9.txt values9.txt",
    "python S2H.py 127.0.0.1:5010 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\10.txt values10.txt",
    "python S2H.py 127.0.0.1:5011 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\11.txt values11.txt",
    "python S2H.py 127.0.0.1:5012 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\12.txt values12.txt",
    "python S2H.py 127.0.0.1:5013 C:\\Users\\nanam\\Documents\\EP_SD\\topGabJu\\13.txt values13.txt"
]

# Executa cada comando sequencialmente com pausa de 3 segundos
for cmd in commands:
    subprocess.Popen(["start", "cmd", "/k", cmd], shell=True)
    