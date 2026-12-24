from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.services.resume_service import ResumeService, get_resume_service


class CareerAssistantService:
    """Personalized career assistant powered by LangChain and OpenAI."""

    def __init__(self, resume_service: ResumeService | None = None) -> None:
        self.resume_service = resume_service or get_resume_service()
        self.model = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key)
        self.prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a careful career coach. Use the resume context and answer with practical, concise advice.",
                ),
                ("human", "Resume context:\n{resume_context}\n\nQuestion:\n{question}"),
            ]
        )

    async def answer_question(self, question: str, user_id: str, resume_id: str | None = None) -> str:
        resume_context = "No resume context provided yet."
        if resume_id is not None:
            resume_context = await self.resume_service.get_resume_text(resume_id, user_id)

        chain = self.prompt | self.model
        response = await chain.ainvoke({"resume_context": resume_context, "question": question})
        return response.content if hasattr(response, "content") else str(response)


def get_career_assistant_service() -> CareerAssistantService:
    return CareerAssistantService()
