from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class QueueItemFactors:
    base_priority: float
    enqueued_at: float
    deadline: Optional[float] = None


class WeightedPriorityScorer:
    """Calcula uma pontuacao de prioridade dinamica para itens de fila,
    combinando tres fatores ponderaveis: a prioridade base do item
    (definida por quem o enfileirou), o tempo de espera na fila
    (envelhecimento, para evitar inanicao de itens de baixa prioridade
    que nunca seriam processados em uma fila de prioridade pura) e a
    proximidade de um prazo (SLA), quando houver.

    Uma fila de prioridade ingenua (so a prioridade base) sofre de
    inanicao: um item de baixa prioridade pode esperar indefinidamente
    se itens de alta prioridade continuarem chegando. O termo de
    envelhecimento resolve isso aumentando gradualmente a pontuacao
    efetiva de um item conforme ele espera, garantindo que eventualmente
    ele suba ao topo mesmo sem prioridade base alta. O termo de prazo
    (deadline) prioriza itens que estao prestes a violar um SLA,
    independente da prioridade base ou do tempo de espera.
    """

    def __init__(self, weight_base: float = 1.0, weight_wait: float = 1.0, weight_deadline: float = 1.0):
        self._weight_base = weight_base
        self._weight_wait = weight_wait
        self._weight_deadline = weight_deadline

    def score(self, factors: QueueItemFactors, now: float) -> float:
        wait_seconds = max(0.0, now - factors.enqueued_at)
        base_term = factors.base_priority * self._weight_base
        wait_term = (wait_seconds / 60.0) * self._weight_wait

        deadline_term = 0.0
        if factors.deadline is not None:
            seconds_remaining = max(0.0, factors.deadline - now)
            deadline_term = self._weight_deadline / (1.0 + seconds_remaining / 60.0)

        return base_term + wait_term + deadline_term


class ScoredPriorityQueue:
    """Fila que ordena itens pela pontuacao do `WeightedPriorityScorer`,
    reavaliada a cada `pop_highest` -- diferente de uma heap estatica,
    a pontuacao de um item muda com o tempo (envelhecimento, urgencia de
    prazo), entao a ordem de saida nao e fixa no momento da insercao."""

    def __init__(self, scorer: WeightedPriorityScorer):
        self._scorer = scorer
        self._items: Dict[str, QueueItemFactors] = {}

    def enqueue(self, item_id: str, factors: QueueItemFactors) -> None:
        self._items[item_id] = factors

    def pop_highest(self, now: float) -> Optional[str]:
        if not self._items:
            return None

        best_item_id = max(
            self._items.keys(),
            key=lambda item_id: self._scorer.score(self._items[item_id], now),
        )
        del self._items[best_item_id]
        return best_item_id

    def peek_scores(self, now: float) -> List[tuple]:
        scored = [(item_id, self._scorer.score(factors, now)) for item_id, factors in self._items.items()]
        return sorted(scored, key=lambda pair: pair[1], reverse=True)

    def __len__(self) -> int:
        return len(self._items)
