from app.intelligence.knowledge_engine import KnowledgeEngine


knowledge_engine = KnowledgeEngine()


def save_knowledge(
    category,
    title,
    content
):

    return knowledge_engine.add_knowledge(
        category,
        title,
        content
    )


def search_knowledge(category=None):

    return knowledge_engine.search(category)