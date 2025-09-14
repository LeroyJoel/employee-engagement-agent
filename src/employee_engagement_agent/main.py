#!/usr/bin/env python
import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import warnings
import pandas as pd
import numpy as np
from datetime import datetime

# from employee_engagement_agent.crew import EmployeeEngagementAgent
from crew import EmployeeEngagementAgent

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

def convert_numpy_types(obj):
    """
    Recursively convert numpy types to native Python types for JSON serialization.
    """
    if isinstance(obj, dict):
        return {key: convert_numpy_types(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif pd.isna(obj):
        return None
    else:
        return obj

def process_survey_data(survey_data):
    """
    Process and format survey data for the crew agents.
    
    Args:
        survey_data: List of dictionaries containing survey responses
    
    Returns:
        dict: Formatted data for crew processing
    """
    if not survey_data:
        return {"survey_summary": "No survey data provided"}
    
    # Convert to DataFrame for easier analysis
    df = pd.DataFrame(survey_data)
    
    # Basic statistics
    total_responses = len(df)
    
    # Try to identify common survey columns
    engagement_columns = []
    text_columns = []
    rating_columns = []
    
    for col in df.columns:
        col_lower = col.lower()
        # Check for text feedback columns
        if any(keyword in col_lower for keyword in ['comment', 'feedback', 'suggestion', 'text', 'open']):
            text_columns.append(col)
        # Check for rating/score columns
        elif any(keyword in col_lower for keyword in ['rating', 'score', 'satisfaction', 'engagement', 'scale']):
            rating_columns.append(col)
        # Check for engagement-related columns
        elif any(keyword in col_lower for keyword in ['engagement', 'morale', 'happiness', 'satisfaction']):
            engagement_columns.append(col)
    
    # Prepare formatted data
    formatted_data = {
        "total_responses": int(total_responses),  # Ensure it's Python int
        "survey_columns": list(df.columns),
        "engagement_columns": engagement_columns,
        "rating_columns": rating_columns,
        "text_columns": text_columns,
        "sample_responses": survey_data[:10] if len(survey_data) > 10 else survey_data,
    }
    
    # Handle data_summary with proper type conversion
    try:
        if not df.empty:
            summary = df.describe(include='all').to_dict()
            # Convert numpy types to native Python types
            formatted_data["data_summary"] = convert_numpy_types(summary)
        else:
            formatted_data["data_summary"] = {}
    except Exception as e:
        print(f"Warning: Could not generate data summary: {e}")
        formatted_data["data_summary"] = {}
    
    # Extract text feedback if available
    if text_columns:
        all_feedback = []
        for col in text_columns:
            feedback_list = df[col].dropna().tolist()
            all_feedback.extend([f"{col}: {feedback}" for feedback in feedback_list if str(feedback).strip()])
        formatted_data["text_feedback"] = all_feedback[:50]  # Limit for context
    else:
        formatted_data["text_feedback"] = []
    
    # Calculate basic engagement metrics if rating columns exist
    if rating_columns:
        metrics = {}
        for col in rating_columns:
            try:
                # Convert to numeric if possible
                numeric_col = pd.to_numeric(df[col], errors='coerce')
                if not numeric_col.isna().all():
                    # Convert all numpy types to Python native types
                    metrics[col] = {
                        "mean": float(numeric_col.mean()) if not pd.isna(numeric_col.mean()) else None,
                        "median": float(numeric_col.median()) if not pd.isna(numeric_col.median()) else None,
                        "std": float(numeric_col.std()) if not pd.isna(numeric_col.std()) else None,
                        "count": int(numeric_col.count())
                    }
            except Exception as e:
                print(f"Warning: Could not process column {col}: {e}")
                continue
        formatted_data["rating_metrics"] = metrics
    else:
        formatted_data["rating_metrics"] = {}
    
    return formatted_data

def run_with_inputs(inputs: dict):
    """
    Run the Employee Engagement Agent crew with custom inputs.
    Used by the Streamlit app to pass survey data.
    """
    try:
        # Extract and process survey data
        survey_data = inputs.get("survey_data", [])
        
        if not survey_data:
            return "No survey data provided. Please upload a survey file with employee responses."
        
        # Process the survey data
        processed_data = process_survey_data(survey_data)
        
        # Create comprehensive inputs for the crew - only use basic data types
        crew_inputs = {
            'survey_data': survey_data,
            'current_year': str(datetime.now().year),
            'analysis_date': datetime.now().strftime('%Y-%m-%d'),
            'total_responses': processed_data.get('total_responses', 0),
            'survey_columns': processed_data.get('survey_columns', []),
            'text_feedback': processed_data.get('text_feedback', []),
            'rating_metrics': processed_data.get('rating_metrics', {}),
            'data_summary': processed_data.get('data_summary', {}),
            'engagement_columns': processed_data.get('engagement_columns', []),
            'rating_columns': processed_data.get('rating_columns', []),
            'text_columns': processed_data.get('text_columns', [])
        }
        
        # Double-check all values are serializable
        crew_inputs = convert_numpy_types(crew_inputs)
        
        print(f"DEBUG: Processing {len(survey_data)} survey responses")
        print(f"DEBUG: Survey columns: {processed_data.get('survey_columns', [])}")
        
        result = EmployeeEngagementAgent().crew().kickoff(inputs=crew_inputs)
        return result
        
    except Exception as e:
        print(f"DEBUG: Error in crew execution: {e}")
        import traceback
        print(f"DEBUG: Traceback: {traceback.format_exc()}")
        return f"""
        # Employee Engagement Analysis Error

        **Error occurred while processing survey data:**
        {str(e)}

        **Debug Information:**
        - Survey responses received: {len(inputs.get('survey_data', []))}
        - Data type: {type(inputs.get('survey_data', []))}

        **Troubleshooting:**
        - Ensure survey data contains valid employee responses
        - Check that the CSV/Excel file has proper headers
        - Verify the file is not corrupted
        """

def run():
    """
    Run the crew with sample data.
    """
    # Sample survey data for testing
    sample_survey_data = [
        {
            "employee_id": "EMP001",
            "engagement_rating": 7,
            "job_satisfaction": 6,
            "work_life_balance": 8,
            "feedback": "I enjoy working here but would like more recognition for my efforts.",
            "department": "Marketing"
        },
        {
            "employee_id": "EMP002", 
            "engagement_rating": 9,
            "job_satisfaction": 9,
            "work_life_balance": 7,
            "feedback": "Great team environment and good growth opportunities.",
            "department": "Engineering"
        },
        {
            "employee_id": "EMP003",
            "engagement_rating": 4,
            "job_satisfaction": 3,
            "work_life_balance": 5,
            "feedback": "Workload is too high and management communication could be better.",
            "department": "Customer Service"
        }
    ]
    
    inputs = {
        'survey_data': sample_survey_data,
        'current_year': str(datetime.now().year)
    }
    
    try:
        result = run_with_inputs(inputs)
        print(result)
    except Exception as e:
        raise Exception(f"An error occurred while running the crew: {e}")

def train():
    """
    Train the crew for a given number of iterations.
    """
    inputs = {
        "topic": "Employee Engagement",
        'current_year': str(datetime.now().year)
    }
    try:
        EmployeeEngagementAgent().crew().train(n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs)

    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")

def replay():
    """
    Replay the crew execution from a specific task.
    """
    try:
        EmployeeEngagementAgent().crew().replay(task_id=sys.argv[1])

    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")

def test():
    """
    Test the crew execution and returns the results.
    """
    inputs = {
        "topic": "Employee Engagement",
        "current_year": str(datetime.now().year)
    }
    
    try:
        EmployeeEngagementAgent().crew().test(n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs)

    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")

# For testing
if __name__ == "__main__":
    run()