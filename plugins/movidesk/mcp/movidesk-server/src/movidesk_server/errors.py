"""Erros acionáveis (TOOLS.md §7).

Todo erro diz o que houve, o que fazer e, quando ajuda, um exemplo. O texto nunca
contém a URL da chamada, porque o token da API vai na query string.
"""

from __future__ import annotations


class MovideskError(Exception):
    def __init__(self, code: str, what: str, todo: str = "", example: str = "") -> None:
        self.code = code
        self.what = what
        self.todo = todo
        self.example = example
        super().__init__(self.render())

    def render(self) -> str:
        parts = [f"[{self.code}] {self.what}"]
        if self.todo:
            parts.append(self.todo)
        if self.example:
            parts.append(f"Exemplo: {self.example}")
        return " ".join(parts)


def token_missing() -> MovideskError:
    return MovideskError(
        "TOKEN_MISSING",
        "O token da API do Movidesk não está configurado.",
        "Configure em /plugin → movidesk → Token da API. Não cole o token no chat: ele vai na URL da API e ficaria no histórico.",
    )


def agent_email_missing() -> MovideskError:
    return MovideskError(
        "AGENT_EMAIL_MISSING",
        "`me` precisa do seu e-mail no Movidesk, que não está configurado.",
        "Configure \"Seu e-mail no Movidesk\" em /plugin → movidesk, ou passe o e-mail do agente no lugar de `me`.",
        'owner: "fulano@rozac.com.br"',
    )


def invalid_input(what: str, todo: str = "", example: str = "") -> MovideskError:
    return MovideskError("INVALID_INPUT", what, todo, example)


def check_choice(field: str, values: str | list[str] | None, valid: tuple[str, ...]) -> None:
    """Recusa valor fora de uma lista fechada, com os valores válidos. Sem normalizar: a grafia
    exata é a que vale no Movidesk, e corrigir em silêncio esconderia o erro em outro lugar."""
    for value in [values] if isinstance(values, str) else values or []:
        if value not in valid:
            raise invalid_input(f"`{value}` não é um valor de `{field}` no Movidesk da ROZAC.",
                                "Valores válidos: " + ", ".join(f"`{v}`" for v in valid) + ". Confirme com o dev qual usar.",
                                example=f'{field}: "{valid[0]}"')


def rate_limited(wait_seconds: int) -> MovideskError:
    return MovideskError(
        "RATE_LIMITED",
        "Limite de 10 requisições por minuto da API do Movidesk atingido.",
        f"Aguarde {wait_seconds} s antes de chamar de novo. Não repita antes: a API aumenta o bloqueio a cada falha.",
    )


def conflict() -> MovideskError:
    return MovideskError(
        "CONFLICT",
        "O chamado foi alterado depois do dry_run.",
        "Rode o dry_run de novo e mostre o diff novo ao dev antes de aplicar.",
    )
