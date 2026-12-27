class Message:
    __slots__ = ("role", "content", "thinking", "child")

    def __init__(self, role: str, content: str, thinking: str = None, child: "Message"=None):
        self.role = role
        self.content = content
        self.thinking = thinking
        self.child = child

    @staticmethod
    def fromDict(dict: dict) -> "Message":
        child = dict.get("child", None)
        if child is not None:
            messages = []
            for entry in child:
                messages.append(Message.fromDict(entry))

            child = messages

        return Message(
            role=dict.get("role", "unknown"),
            content=dict.get("content", ""),
            child=child
        )

    @property
    def asDict(self):
        if self.child is not None:
            child = []
            for message in self.child:
                child.append(message.asDict)
        else:
            child = None

        return {
            "role": self.role,
            "content": self.content,
            "thinking": self.thinking,
            "child": child
            }