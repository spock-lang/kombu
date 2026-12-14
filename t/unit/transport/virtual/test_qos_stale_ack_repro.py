"""
Regression test: QoS.can_consume() / can_consume_max_estimate() must not count
dirty tags absent from _delivered (which bypassed prefetch_count on duplicate/stale
acks), and QoS.reject(requeue=True) must not requeue an already-acked message.
"""
from __future__ import annotations

from kombu import Connection, Exchange, Producer, Queue


def test_duplicate_or_stale_ack_does_not_bypass_prefetch_count():
    with Connection("memory://") as conn:
        ch = conn.channel()
        qos = ch.qos
        qos.prefetch_count = 1
        qos.append({"m": 1}, 1)
        assert not qos.can_consume()
        assert qos.can_consume_max_estimate() == 0

        qos.ack(1)
        qos.append({"m": 2}, 2)  # flushes tag 1 from _delivered
        assert not qos.can_consume()
        assert qos.can_consume_max_estimate() == 0

        # Stale/duplicate ack for already-flushed tag 1 must not allow consuming past prefetch_count
        qos.ack(1)
        qos.ack(999)
        assert not qos.can_consume()
        assert qos.can_consume_max_estimate() == 0


def test_reject_requeue_on_already_acked_tag_does_not_duplicate_message():
    with Connection("memory://") as conn:
        ch = conn.channel()
        ex = Exchange("ex", type="direct")
        q = Queue("q", exchange=ex, routing_key="rk")
        q(ch).declare()
        Producer(ch, exchange=ex, routing_key="rk").publish({"id": 1})

        msg = ch.basic_get("q", no_ack=False)
        assert msg is not None
        tag = msg.delivery_tag
        ch.qos.ack(tag)
        # Reject with requeue=True after ack (before _flush) must NOT requeue the acked message
        ch.qos.reject(tag, requeue=True)
        assert ch.basic_get("q", no_ack=True) is None
