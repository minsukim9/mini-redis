"""An in-process publish/subscribe implementation.

The exercise is single-process and CLI-only; a separate network
listener is out of scope, so this module models the subscriber side
directly. Each subscriber owns a message buffer.
"""


class Subscription:
    """A subscriber attached to one channel."""

    __slots__ = ("channel", "_messages")

    def __init__(self, channel):
        self.channel = channel
        self._messages = []

    def enqueue(self, message):
        self._messages.append(message)

    def dequeue(self):
        if not self._messages:
            return None
        return self._messages.pop(0)

    def pending(self):
        return len(self._messages)


class PubSubManager:
    """A registry of subscriptions which routes published messages."""

    __slots__ = ("_subscriptions",)

    def __init__(self):
        self._subscriptions = []

    def subscribe(self, channel):
        """Attach a new subscriber to ``channel`` and return it."""
        subscription = Subscription(channel)
        self._subscriptions.append(subscription)
        return subscription

    def unsubscribe(self, subscription):
        """Remove a subscription if it is currently registered."""
        try:
            self._subscriptions.remove(subscription)
        except ValueError:
            pass

    def publish(self, channel, message):
        """Publish ``message`` to all subscribers of ``channel``.

        Returns the number of subscribers that received the message.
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
