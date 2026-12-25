import pytest

from priority_scorer.scorer import QueueItemFactors, WeightedPriorityScorer, ScoredPriorityQueue


def test_higher_base_priority_yields_higher_score_all_else_equal():
    scorer = WeightedPriorityScorer()
    low = QueueItemFactors(base_priority=1, enqueued_at=0)
    high = QueueItemFactors(base_priority=10, enqueued_at=0)

    assert scorer.score(high, now=0) > scorer.score(low, now=0)


def test_longer_wait_time_increases_score_aging_effect():
    scorer = WeightedPriorityScorer()
    factors = QueueItemFactors(base_priority=1, enqueued_at=0)

    score_early = scorer.score(factors, now=10)
    score_later = scorer.score(factors, now=1000)
    assert score_later > score_early


def test_aging_eventually_lets_low_priority_item_overtake_high_priority_item():
    scorer = WeightedPriorityScorer(weight_base=1.0, weight_wait=1.0)
    low_priority_old = QueueItemFactors(base_priority=1, enqueued_at=0)
    high_priority_new = QueueItemFactors(base_priority=5, enqueued_at=1000)

    # apos esperar muito tempo, o item de baixa prioridade deve superar o novo item de alta prioridade
    assert scorer.score(low_priority_old, now=1000) > scorer.score(high_priority_new, now=1000)


def test_closer_deadline_yields_higher_score_than_distant_deadline():
    scorer = WeightedPriorityScorer()
    urgent = QueueItemFactors(base_priority=1, enqueued_at=0, deadline=60)
    not_urgent = QueueItemFactors(base_priority=1, enqueued_at=0, deadline=100000)

    assert scorer.score(urgent, now=0) > scorer.score(not_urgent, now=0)


def test_item_without_deadline_has_no_deadline_term():
    scorer = WeightedPriorityScorer(weight_base=0, weight_wait=0, weight_deadline=5)
    no_deadline = QueueItemFactors(base_priority=0, enqueued_at=0, deadline=None)
    assert scorer.score(no_deadline, now=0) == 0.0


def test_zero_weight_disables_a_factor():
    scorer = WeightedPriorityScorer(weight_base=0, weight_wait=1.0, weight_deadline=0)
    item_high_priority = QueueItemFactors(base_priority=1000, enqueued_at=0)
    item_low_priority = QueueItemFactors(base_priority=0, enqueued_at=0)

    # com weight_base=0, a prioridade base nao deveria influenciar o score
    assert scorer.score(item_high_priority, now=0) == scorer.score(item_low_priority, now=0)


def test_queue_pops_item_with_highest_current_score():
    scorer = WeightedPriorityScorer()
    queue = ScoredPriorityQueue(scorer)
    queue.enqueue("baixa", QueueItemFactors(base_priority=1, enqueued_at=0))
    queue.enqueue("alta", QueueItemFactors(base_priority=10, enqueued_at=0))

    assert queue.pop_highest(now=0) == "alta"


def test_popped_item_is_removed_from_queue():
    scorer = WeightedPriorityScorer()
    queue = ScoredPriorityQueue(scorer)
    queue.enqueue("item-1", QueueItemFactors(base_priority=1, enqueued_at=0))

    queue.pop_highest(now=0)
    assert len(queue) == 0
    assert queue.pop_highest(now=0) is None


def test_queue_reflects_aging_at_pop_time_not_enqueue_time():
    scorer = WeightedPriorityScorer()
    queue = ScoredPriorityQueue(scorer)
    queue.enqueue("velho-baixa-prioridade", QueueItemFactors(base_priority=1, enqueued_at=0))
    queue.enqueue("novo-alta-prioridade", QueueItemFactors(base_priority=3, enqueued_at=900))

    # no instante 900, o item antigo envelheceu o suficiente para superar o novo
    assert queue.pop_highest(now=900) == "velho-baixa-prioridade"


def test_peek_scores_returns_items_sorted_descending():
    scorer = WeightedPriorityScorer()
    queue = ScoredPriorityQueue(scorer)
    queue.enqueue("baixa", QueueItemFactors(base_priority=1, enqueued_at=0))
    queue.enqueue("alta", QueueItemFactors(base_priority=10, enqueued_at=0))

    scores = queue.peek_scores(now=0)
    assert [item_id for item_id, _ in scores] == ["alta", "baixa"]


def test_pop_highest_on_empty_queue_returns_none():
    scorer = WeightedPriorityScorer()
    queue = ScoredPriorityQueue(scorer)
    assert queue.pop_highest(now=0) is None
