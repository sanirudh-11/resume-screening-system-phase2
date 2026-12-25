from dialogue_manager import DialogueManager


class Chatbot:
    def __init__(self):
        self.dm = DialogueManager()

    def greet(self):
        return (
            "Hi! I'm the offline, rule-based resume screening assistant. "
            "I use facts, rules, and inference (no AI API).\n"
            "Try: 'is Alice eligible for J1', 'skills of Bob', "
            "'compare Alice and Bob', 'list jobs', or 'why is Alice eligible for J1?'.\n"
            "Type 'quit' to exit."
        )

    def reply(self, message):
        if not message or not message.strip():
            return "Please type a question."
        return self.dm.process(message.strip())

    def run_cli(self):
        print(self.greet())
        print("-" * 60)
        while True:
            try:
                user = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye!")
                break
            if user.lower() in {"quit", "exit", "bye"}:
                print("Goodbye!")
                break
            response = self.reply(user)
            print(f"\nBot: {response}")


def main():
    bot = Chatbot()
    bot.run_cli()


if __name__ == "__main__":
    main()
