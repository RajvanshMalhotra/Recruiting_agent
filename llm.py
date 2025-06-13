# LLM integration

class DummyLLM:
    def invoke(self, prompt):
        return '{"action":"stop","reason":"done"}'

def get_llm():
    return DummyLLM()
