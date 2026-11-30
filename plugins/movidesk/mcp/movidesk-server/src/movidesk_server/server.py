"""Ponto de entrada do servidor MCP (stdio). TODO (Fase 4): registrar as tools."""

import sys


def main() -> None:
    # stdout é reservado ao protocolo MCP; avisos vão para stderr.
    print("movidesk-server: ainda não implementado (Fase 4).", file=sys.stderr)
    sys.exit(1)
