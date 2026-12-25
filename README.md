# Weighted Priority Queue Scorer

Calcula uma pontuacao de prioridade dinamica para itens de fila,
combinando prioridade base, tempo de espera (envelhecimento, para
evitar inanicao) e proximidade de um prazo (SLA) — uma fila cuja ordem
de saida se reavalia com o tempo, nao apenas no momento da insercao.

## Funcionalidades

- `WeightedPriorityScorer.score(factors, now)`: combina os tres
  fatores ponderaveis em uma unica pontuacao numerica.
- `ScoredPriorityQueue.enqueue(item_id, factors)` /
  `pop_highest(now)`: fila cujo item removido e sempre o de maior
  pontuacao NO MOMENTO da remocao, reavaliada a cada chamada.
- `peek_scores(now)`: lista todos os itens com suas pontuacoes atuais,
  em ordem decrescente, sem remove-los.

## Problema resolvido

Uma fila de prioridade baseada apenas na prioridade base sofre de
inanicao: se itens de alta prioridade continuarem chegando, um item de
baixa prioridade pode nunca ser processado. Por outro lado, ignorar a
prioridade base e processar estritamente por ordem de chegada (FIFO)
ignora a urgencia real de negocio de alguns itens. Este scorer resolve
os dois problemas combinando os fatores: o termo de ENVELHECIMENTO
garante que todo item eventualmente suba ao topo da fila, mesmo com
prioridade base baixa, conforme o tempo de espera cresce; o termo de
PRAZO prioriza itens proximos de violar um SLA, independente dos outros
dois fatores. Os pesos de cada termo sao configuraveis, permitindo
ajustar o equilibrio entre urgencia de negocio, justica (evitar
inanicao) e cumprimento de SLA conforme a necessidade do sistema.

## Arquitetura

- `src/priority_scorer/scorer.py` — `WeightedPriorityScorer.score()`:
  soma tres termos independentes (`base_term`, `wait_term`,
  `deadline_term`); o termo de prazo usa
  `peso / (1 + segundos_restantes/60)`, que cresce suavemente conforme
  o prazo se aproxima, sem explodir para infinito. `ScoredPriorityQueue`
  reavalia `score()` para TODOS os itens a cada `pop_highest`, entao a
  ordem de saida reflete o estado atual do tempo, nao a ordem de
  insercao.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from priority_scorer.scorer import QueueItemFactors, WeightedPriorityScorer, ScoredPriorityQueue
import time

scorer = WeightedPriorityScorer(weight_base=1.0, weight_wait=0.5, weight_deadline=2.0)
queue = ScoredPriorityQueue(scorer)

queue.enqueue("ticket-42", QueueItemFactors(base_priority=3, enqueued_at=time.time(), deadline=time.time() + 3600))

proximo_item = queue.pop_highest(now=time.time())
```

## Testes

```powershell
pytest -v
```

11 testes cobrindo influencia da prioridade base, efeito do
envelhecimento ao longo do tempo, um item de baixa prioridade superando
um de alta prioridade apos espera suficiente, urgencia de prazo mais
proximo vs. distante, ausencia de termo de prazo quando nao ha deadline,
desativacao de um fator com peso zero, remocao do item de maior
pontuacao da fila, reavaliacao da pontuacao no momento do pop (nao do
enqueue), ordenacao decrescente de `peek_scores` e fila vazia.

## Limitacoes conhecidas

- A funcao de combinacao dos tres fatores e uma soma linear simples;
  um sistema de producao poderia precisar de funcoes nao lineares mais
  sofisticadas (ex: prioridade multiplicativa) dependendo do dominio.
- `pop_highest` e O(n) a cada chamada (reavalia todos os itens); para
  filas muito grandes com pops frequentes, uma estrutura de dados mais
  sofisticada (heap reavaliada preguicosamente) seria mais eficiente.

## Licenca

MIT
