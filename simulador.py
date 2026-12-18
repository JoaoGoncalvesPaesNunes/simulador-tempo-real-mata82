"""Escalonamento global preemptivo de tarefas periódicas em CPUs idênticas."""

from dataclasses import dataclass
from heapq import heappop, heappush, nsmallest
from itertools import count
from numbers import Integral


def _inteiro(valor: int, campo: str, minimo: int = 1) -> int:
    if isinstance(valor, bool) or not isinstance(valor, Integral) or valor < minimo:
        raise ValueError(f"{campo} deve ser um inteiro maior ou igual a {minimo}.")
    return int(valor)


@dataclass(frozen=True)
class Tarefa:
    """C é o tempo de execução, T o período, D o prazo relativo e O o offset."""

    nome: str
    c: int
    t: int
    d: int
    o: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.nome, str) or not self.nome.strip():
            raise ValueError("Informe o nome da tarefa.")
        object.__setattr__(self, "nome", self.nome.strip())
        for campo in ("c", "t", "d", "o"):
            minimo = 0 if campo == "o" else 1
            object.__setattr__(self, campo, _inteiro(getattr(self, campo), campo.upper(), minimo))


@dataclass(frozen=True)
class Segmento:
    """Intervalo [início, fim) de uma CPU. Tarefa ausente indica ociosidade."""

    cpu: int
    inicio: int
    fim: int
    tarefa: str | None
    instancia: str | None


@dataclass
class Resultado:
    instantes: list[int]
    segmentos: list[Segmento]
    eventos: dict[int, list[str]]
    concluidas: int
    perdidos: int


@dataclass(eq=False)
class _Instancia:
    tarefa: Tarefa
    numero: int
    liberacao: int
    restante: int
    ultima_cpu: int | None = None

    @property
    def nome(self) -> str:
        return f"{self.tarefa.nome}-J{self.numero}"

    @property
    def prazo(self) -> int:
        return self.liberacao + self.tarefa.d


# O heap desempata eventos simultâneos pela ordem prazo, liberação e fim.
# Conclusões são detectadas diretamente nas CPUs antes de ler o heap.
_PRAZO, _LIBERACAO, _FIM = range(3)
_LIMITE_INSTANCIAS = 3000


def _escalonar(prontas: set[_Instancia], atuais: list[_Instancia | None], algoritmo: str) -> list[_Instancia | None]:
    def prioridade(instancia: _Instancia) -> tuple[int, int, str, int]:
        principal = instancia.tarefa.t if algoritmo == "RM" else instancia.prazo
        return principal, instancia.liberacao, instancia.tarefa.nome, instancia.numero

    escolhidas = nsmallest(len(atuais), prontas, key=prioridade)
    novas = [instancia if instancia in escolhidas else None for instancia in atuais]
    pendentes = [instancia for instancia in escolhidas if instancia not in novas]
    for instancia in pendentes:
        anterior = instancia.ultima_cpu
        if anterior is not None and novas[anterior] is None:
            novas[anterior] = instancia
    for instancia in pendentes:
        if instancia not in novas:
            novas[novas.index(None)] = instancia
    return novas


def simular(tarefas: list[Tarefa], algoritmo: str, processadores: int, horizonte: int) -> Resultado:
    """Ativa em [0, H) e avalia conclusões e prazos até H, inclusive."""
    if not isinstance(algoritmo, str) or algoritmo.upper() not in ("RM", "EDF"):
        raise ValueError("Escolha RM ou EDF.")
    algoritmo = algoritmo.upper()
    processadores = _inteiro(processadores, "Quantidade de processadores")
    horizonte = _inteiro(horizonte, "Horizonte")
    if processadores > 4:
        raise ValueError("Use de 1 a 4 processadores.")
    if not tarefas or any(not isinstance(tarefa, Tarefa) for tarefa in tarefas):
        raise ValueError("Informe pelo menos uma tarefa válida.")
    if len({tarefa.nome for tarefa in tarefas}) != len(tarefas):
        raise ValueError("Os nomes das tarefas devem ser únicos.")
    quantidade = sum(1 + (horizonte - 1 - tarefa.o) // tarefa.t for tarefa in tarefas if tarefa.o < horizonte)
    if quantidade > _LIMITE_INSTANCIAS:
        raise ValueError(f"O cenário gera mais de {_LIMITE_INSTANCIAS} instâncias. Reduza o horizonte ou aumente os períodos.")

    agenda: list[tuple[int, int, int, _Instancia | None]] = []
    ordem = count()

    def agendar(tempo: int, tipo: int, instancia: _Instancia | None = None) -> None:
        heappush(agenda, (tempo, tipo, next(ordem), instancia))

    agendar(horizonte, _FIM)
    for tarefa in tarefas:
        if tarefa.o < horizonte:
            agendar(tarefa.o, _LIBERACAO, _Instancia(tarefa, 1, tarefa.o, tarefa.c))

    resultado = Resultado([0], [], {0: ["Início da simulação"]}, 0, 0)
    prontas: set[_Instancia] = set()
    atuais: list[_Instancia | None] = [None] * processadores
    inicios = [0] * processadores
    agora = 0

    while agenda:
        # EVENTOS DISCRETOS: salta para o primeiro evento da fila ou conclusão.
        # A previsão de conclusão usa só as CPUs atuais, mesmo após uma preempção.
        conclusao = min((agora + item.restante for item in atuais if item is not None), default=horizonte)
        proximo = min(agenda[0][0], conclusao)
        for item in atuais:
            if item is not None:
                item.restante -= proximo - agora
        agora = proximo
        if agora != resultado.instantes[-1]:
            resultado.instantes.append(agora)
        eventos = resultado.eventos.setdefault(agora, [])

        # Concluir antes de avaliar o prazo conta como pontual se os instantes coincidirem.
        for cpu, item in enumerate(atuais, 1):
            if item is not None and item.restante == 0:
                prontas.remove(item)
                resultado.concluidas += 1
                eventos.append(f"CPU {cpu}: {item.nome} concluiu")
        while agenda and agenda[0][0] == agora:
            _, tipo, _, item = heappop(agenda)
            if item is None:  # Somente o evento de fim não tem instância.
                eventos.append("Fim da simulação")
            elif tipo == _PRAZO:
                if item.restante > 0:
                    resultado.perdidos += 1
                    eventos.append(f"Prazo perdido: {item.nome}")
                else:
                    eventos.append(f"Prazo cumprido: {item.nome}")
            else:
                prontas.add(item)
                eventos.append(f"Liberação: {item.nome}")
                if item.prazo <= horizonte:
                    agendar(item.prazo, _PRAZO, item)
                tarefa = item.tarefa
                seguinte = agora + tarefa.t
                if seguinte < horizonte:
                    agendar(seguinte, _LIBERACAO, _Instancia(tarefa, item.numero + 1, seguinte, tarefa.c))

        # Só escolha quem roda depois de consumir todos os eventos do mesmo instante.
        fim = agora == horizonte
        novas = [None] * processadores if fim else _escalonar(prontas, atuais, algoritmo)
        for cpu, (anterior, nova) in enumerate(zip(atuais, novas)):
            if anterior is nova and not fim:
                continue
            if inicios[cpu] < agora:
                resultado.segmentos.append(Segmento(
                    cpu + 1, inicios[cpu], agora,
                    anterior.tarefa.nome if anterior else None,
                    anterior.nome if anterior else None,
                ))
            inicios[cpu] = agora
            if fim:
                continue
            if anterior and anterior.restante > 0:
                eventos.append(f"CPU {cpu + 1}: {anterior.nome} preemptada")
            if nova is None:
                eventos.append(f"CPU {cpu + 1}: ociosa")
            else:
                acao = "iniciou" if nova.ultima_cpu is None else "retomou"
                if nova.ultima_cpu is not None and nova.ultima_cpu != cpu:
                    acao += f" após migrar da CPU {nova.ultima_cpu + 1}"
                eventos.append(f"CPU {cpu + 1}: {nova.nome} {acao}")
                nova.ultima_cpu = cpu
        atuais = novas

    return resultado
