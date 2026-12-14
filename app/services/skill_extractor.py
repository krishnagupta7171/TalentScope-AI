import json
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


def extract_skills(description: str) -> list[str]:
    
    #Dynamically extract hard and soft skills from a job description.
    

    if not description or not description.strip():
        return []

    load_dotenv()

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError("GOOGLE_API_KEY is missing.")

    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash",google_api_key=api_key,temperature=0.1,)

    prompt = f"""
    You are an expert recruitment market analyst.

    Extract relevant skills from the following job description.

    Include:
    1. Technical skills and technologies.
    2. Tools and software.
    3. Industry-specific and domain knowledge.
    4. Professional and soft skills.

    Rules:
    - Extract only skills explicitly mentioned or clearly required.
    - Do not invent skills.
    - Exclude generic words such as work, responsibility, and experience.
    - Normalize obvious variations into consistent skill names.
    - Remove duplicate skills.
    - Return only a valid JSON array of strings.
    - Do not include explanations or markdown.

    Job description:
    {description}
    """

    try:
        response = llm.invoke(prompt)

        content = response.content

        if isinstance(content, list):
            content = "".join(
                block.get("text", "") if isinstance(block, dict)
                else str(block)
                for block in content
            )

        skills = json.loads(content)

        if not isinstance(skills, list):
            raise ValueError("Gemini did not return a JSON array.")

        return list(dict.fromkeys(
            skill.strip()
            for skill in skills
            if isinstance(skill, str) and skill.strip()
        ))

    except Exception as error:
        print(f"Skill extraction failed: {error}")
        return []