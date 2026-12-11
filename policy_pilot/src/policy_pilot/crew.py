
from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task

from policy_pilot.tools.policy_retrieval_tool import create_retrieval_tool


class ReActLLM(LLM):
    """LLM wrapper that uses CrewAI ReAct tool parsing instead of native tool calls."""

    def supports_function_calling(self) -> bool:
        return False


@CrewBase
class PolicyPilot:

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    

    llm = LLM(
        model="groq/qwen/qwen3.8-27b",
        temperature=0.2,
        max_tokens=8192,
        timeout=120,
        max_retries=3
    )

    react_llm = ReActLLM(
        model="groq/qwen/qwen3.8-27b",
        temperature=0.2,
        max_tokens=8192,
        timeout=120,
        max_retries=3
    )

   

    def configure_employee_context(
        self,
        employee_country,
        employee_role
    ):
        self.retrieval_tool = create_retrieval_tool(
            employee_country=employee_country,
            employee_role=employee_role
        )

   

    @agent
    def document_analyzer(self) -> Agent:

        return Agent(
            config=self.agents_config["document_analyzer"],
            llm=self.llm,
            verbose=True
        )


    def query_retrieval(self) -> Agent:

        if not hasattr(self, "retrieval_tool"):
            raise ValueError(
                "Configure employee context before creating Query Crew."
            )

        return Agent(
            config=self.agents_config["query_retrieval"],
            tools=[self.retrieval_tool],
            llm=self.react_llm,
            verbose=True
        )

  
    @agent
    def hr_policy_expert(self) -> Agent:

        return Agent(
            config=self.agents_config["hr_policy_expert"],
            llm=self.llm,
            verbose=True
        )

    

    @agent
    def compliance_reviewer(self) -> Agent:

        return Agent(
            config=self.agents_config["compliance_reviewer"],
            llm=self.llm,
            verbose=True
        )

   

    @task
    def document_analysis_task(self) -> Task:

        return Task(
            config=self.tasks_config["document_analysis_task"],
            agent=self.document_analyzer()
        )

    
    @crew
    def document_crew(self) -> Crew:

        return Crew(
            agents=[
                self.document_analyzer()
            ],
            tasks=[
                self.document_analysis_task()
            ],
            process=Process.sequential,
            verbose=True
        )

    

    @crew
    def query_crew(self) -> Crew:

        if not hasattr(self, "retrieval_tool"):
            raise ValueError(
                "Configure employee context before creating Query Crew."
            )

        # Create agents
        retrieval_agent = self.query_retrieval()
        hr_agent = self.hr_policy_expert()
        compliance_agent = self.compliance_reviewer()

        # Task 1: Policy retrieval
        retrieval_task = Task(
            config=self.tasks_config["query_retrieval_task"],
            agent=retrieval_agent
        )

        # Task 2: HR policy answer
        answer_task = Task(
            config=self.tasks_config["hr_policy_answer_task"],
            agent=hr_agent,
            context=[retrieval_task]
        )

        # Task 3: Compliance review
        compliance_task = Task(
            config=self.tasks_config["compliance_review_task"],
            agent=compliance_agent,
            context=[
                retrieval_task,
                answer_task
            ]
        )

        return Crew(
            agents=[
                retrieval_agent,
                hr_agent,
                compliance_agent
            ],
            tasks=[
                retrieval_task,
                answer_task,
                compliance_task
            ],
            process=Process.sequential,
            verbose=True
        )
