from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List

# Defining the EmployeeEngagementAgent crew
@CrewBase
class EmployeeEngagementAgent():
    """EmployeeEngagementAgent crew"""

    agents: List[BaseAgent]
    tasks: List[Task]

    # Load agents and tasks configuration from YAML files
    @agent
    def pulse_survey_analyzer(self) -> Agent:
        return Agent(
            config=self.agents_config['pulse_survey_analyzer'], # type: ignore[index]
            verbose=True
        )

    @agent
    def engagement_insights_agent(self) -> Agent:
        return Agent(
            config=self.agents_config['engagement_insights_agent'], # type: ignore[index]
            verbose=True
        )
    
    @agent
    def suggestion_recommender(self) -> Agent:
        return Agent(
            config=self.agents_config['suggestion_recommender'], # type: ignore[index]
            verbose=True
        )
    
    @agent
    def hr_report_agent(self) -> Agent:
        return Agent(
            config=self.agents_config['hr_report_agent'], # type: ignore[index]
            verbose=True
        )

    # Defining tasks for the crew
    @task
    def analyze_survey_task(self) -> Task:
        return Task(
            config=self.tasks_config['analyze_survey_task'], # type: ignore[index]
        )
    
    @task
    def generate_engagement_insights_task(self) -> Task:
        return Task(
            config=self.tasks_config['generate_engagement_insights_task'], # type: ignore[index]
        )
    
    @task
    def recommend_solutions_task(self) -> Task:
        return Task(
            config=self.tasks_config['recommend_solutions_task'], # type: ignore[index]
        )

    @task
    def generate_engagement_report_task(self) -> Task:
        return Task(
            config=self.tasks_config['generate_engagement_report_task'], # type: ignore[index]
            output_file='report.md'
        )

    @crew
    def crew(self) -> Crew:
        """Creates the EmployeeEngagementAgent crew"""
    
        return Crew(
            agents=self.agents, # Automatically created by the @agent decorator
            tasks=self.tasks, # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
            # process=Process.hierarchical, # In case you wanna use that instead https://docs.crewai.com/how-to/Hierarchical/
        )
