"""단일 프로세스 안에서 동작하는 발행/구독 구현입니다.

네트워크 수신기는 범위에서 제외하며 구독자 동작을 직접 모델링합니다.
콜백이 없는 구독자는 자체 메시지 버퍼를 사용합니다.
"""


class Subscription:
    """하나의 채널에 연결된 구독자입니다."""

    __slots__ = ("channel", "_messages", "_message_handler")

    def __init__(self, channel, message_handler=None):
        self.channel = channel
        self._messages = []
        self._message_handler = message_handler

    def enqueue(self, message):
        """메시지를 콜백으로 전달하거나 내부 버퍼에 저장합니다."""
        if self._message_handler is None:
            self._messages.append(message)
        else:
            self._message_handler(self.channel, message)

    def dequeue(self):
        """가장 오래된 버퍼 메시지를 반환합니다."""
        if not self._messages:
            return None
        return self._messages.pop(0)

    def pending(self):
        """버퍼에 대기 중인 메시지 수를 반환합니다."""
        return len(self._messages)


class PubSubManager:
    """구독을 등록하고 발행 메시지를 전달합니다."""

    __slots__ = ("_subscriptions",)

    def __init__(self):
        self._subscriptions = []

    def subscribe(self, channel, message_handler=None):
        """``channel``에 새 구독자를 연결해 반환합니다."""
        subscription = Subscription(channel, message_handler)
        self._subscriptions.append(subscription)
        return subscription

    def unsubscribe(self, subscription):
        """등록된 구독을 해제합니다."""
        try:
            self._subscriptions.remove(subscription)
        except ValueError:
            pass

    def publish(self, channel, message):
        """``channel``의 모든 구독자에게 ``message``를 발행합니다.

        메시지를 받은 구독자 수를 반환합니다.
        """
        delivered = 0
        for subscription in self._subscriptions:
            if subscription.channel == channel:
                subscription.enqueue(message)
                delivered += 1
        return delivered

    def subscriber_count(self, channel):
        count = 0
        for subscription in self._subscriptions:
            if subscription.channel == channel:
                count += 1
        return count


__all__ = ["Subscription", "PubSubManager"]
