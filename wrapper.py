#!/usr/bin/env python3

import os
import pty
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from colored import Fore, Style



def find_executable(program_name):
    """Busca el ejecutable en PATH y evita los enlaces que apuntan a este script."""
    script_path = Path(__file__).resolve()

    # También acepta una ruta concreta, como ./tool o /usr/local/bin/tool.
    if os.sep in program_name:
        candidate = Path(program_name).expanduser()

        if candidate.is_file() and os.access(candidate, os.X_OK):
            if candidate.resolve() != script_path:
                return str(candidate)

        raise FileNotFoundError(f"Could not find executable: {program_name}")

    # Al buscar en PATH, salta los enlaces del wrapper que apuntan a este script.
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        candidate = Path(entry or ".").expanduser() / program_name

        if candidate.is_file() and os.access(candidate, os.X_OK):
            if candidate.resolve() != script_path:
                return str(candidate)

    raise FileNotFoundError(f"Could not find executable: {program_name}")


def run_with_pty(command, log):
    """Ejecuta un comando en una terminal y guarda lo que muestra."""
    def capture_output(master_fd):
        data = os.read(master_fd, 1024)

        if data:
            log.write(data)
            log.flush()

        # pty.spawn() muestra estos datos en la terminal.
        return data

    wait_status = pty.spawn(command, master_read=capture_output)
    return os.waitstatus_to_exitcode(wait_status)


def run_command(program_name, arguments):
    executable = find_executable(program_name)
    command = [executable, *arguments]

    # Si no hay argumentos o se pidió ayuda, ejecuta el comando sin guardar un registro.
    show_help = not arguments or any(
        argument in {"-h", "--help"} for argument in arguments
    )

    if show_help:
        try:
            print(f'{Fore.light_green}Running from wrapper{Style.reset}')
            return subprocess.run(command).returncode
        except OSError as error:
            print(f"Could not start the program: {error}", file=sys.stderr)
            return 127

    # Si el usuario no pasó -c, se lo añade para que ffuf use colores.
    if program_name == "ffuf" and "-c" not in arguments:
        arguments = ["-c", *arguments]

    command = [executable, *arguments]

    # Guarda los registros en una carpeta con el nombre del programa, aquí mismo.
    log_directory = Path.cwd() / Path(program_name).name

    # El nombre del registro incluye la fecha y la hora, hasta el minuto.
    timestamp = datetime.now().strftime("%Y%m%d-%H%M")
    log_file = log_directory / f"{timestamp}.log"

    log_directory.mkdir(parents=True, exist_ok=True)

    with log_file.open("ab") as log:
        header = (
            f"Command: {shlex.join(command)}\n"
            f"Started: {datetime.now().isoformat()}\n\n"
        )
        log.write(header.encode("utf-8", errors="replace"))
        log.flush()

        try:
            return_code = run_with_pty(command, log)
        except OSError as error:
            print(f"Could not start the program: {error}", file=sys.stderr)
            return 127

        footer = (
            f"\nExit code: {return_code}\n"
            f"Finished: {datetime.now().isoformat()}\n"
            f"{'*'*10}\n"
        )

        log.write(footer.encode("utf-8", errors="replace"))

    print(
        f"\n{Fore.cyan}Log saved to: {log_file}{Style.reset}",
        file=sys.stderr,
    )
    return return_code


def main():
    arguments = sys.argv[1:]

    if not arguments:
        print("Usage: runlog.py <command> [arguments...]", file=sys.stderr)
        return 2

    program_name = arguments.pop(0)

    try:
        return run_command(program_name, arguments)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 127


if __name__ == "__main__":
    raise SystemExit(main())
