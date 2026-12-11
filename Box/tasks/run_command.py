import requests
import os
import sys
from urllib.parse import urlparse
import subprocess
import argparse
from colored import Fore, Style, Back
from datetime import datetime
import shlex
from typing import List
import re



def get_domain(url):
	parsed = urlparse(url)
	full_domain = parsed.hostname
	if full_domain:
		clean_domain = full_domain.removeprefix("www.")
		return clean_domain
	else:
		return parsed.path

def highligth_host(line, host):
  """Resalta todas las apariciones de 'objetivo' dentro de 'linea' sin importar mayúsculas."""
  if not host:
    return line
  # re.escape evita errores si el host tiene puntos (.) u otros símbolos
  patron = re.compile(re.escape(host), re.IGNORECASE)
  return patron.sub(lambda m: f"{Style.bold}{Fore.yellow}{m.group(0)}{Style.reset}", line.strip())

def run_command(url, command:str) -> List[str]|str:
	domain = get_domain(url)
	execute_command = command.replace("%host%", url)
	args = shlex.split(execute_command)
	env = os.environ.copy()
	env["FORCE_COLOR"] = "1"
	env["TERM"] = "xterm-256color"
	
	#args = ["stdbuf", "-oL", "-eL"] + args
	print(f"{Back.white}{Fore.black}{" "*10} {execute_command}{" "*10}{Style.reset}\r\n")
	process = subprocess.Popen(args, 
	                           stdout=subprocess.PIPE, 
							   stderr=subprocess.STDOUT, 
							   text=True, bufsize=1)

	lines = []

	for line in iter(process.stdout.readline, ''):
		output_line = highligth_host(line, domain)
		print(output_line)


		lines.append(line.strip())
	# stdout,stderr = process.communicate()
	
	process.stdout.close()
	process.wait()
	return lines, execute_command

def execute(target:str, args):

	command = args.command
	show_output = args.no_show_output
	save_log = args.no_log==False
	log = args.log
	output = None
	
	now = datetime.now()
	domain = get_domain(target)
	lines, execute_command = run_command(target, command)
	args = shlex.split(command)
	if "proxychains" in args:
		args.remove("proxychains")
	command_name = os.path.basename(args[0])
	
	if not log:
		output = f'{command_name}_{domain}_{now.strftime("%Y_%m_%d")}.log'
	else:
		output = f'{log.replace("%host%",domain+"_" + now.strftime("%Y_%m_%d"))}'

	if save_log:
		stream_output = open(output,'w')
		stream_output.write(f'{execute_command}\r\n')
		stream_output.write(f'{"\n".join(lines)}')
		stream_output.close()



def main(args):

	file_name = args.filename
	prefix = args.prefix
	hosts = []

	if os.path.isfile(file_name):
		with open(file_name, 'r') as fb:
			hosts = fb.readlines()
	else:
		hosts.append(file_name)

	
	for host in hosts:
		url = None
		if prefix:
			url = f'{prefix}{host.strip()}'
		else:
			url = host.strip()

		execute(url, args)
		print('\r\n')


def run(args):
	parser = argparse.ArgumentParser()
	parser.add_argument('-f','--filename', required=True)
	parser.add_argument('-c','--command', required=True, help='Adicionar host para que sea reemplazado host leido del archivo')
	parser.add_argument('-p','--prefix')
	parser.add_argument('--no-show-output', action='store_false')
	parser.add_argument('--no-log', action='store_true', help='Especifica que no desea almacenar la salida')
	parser.add_argument('-l','--log', help="Define el nombre del log. Si requiere con el nombre del host se debe adicionar en cualquier lado host")

	parse_args = parser.parse_args(args)

	main(parse_args)

