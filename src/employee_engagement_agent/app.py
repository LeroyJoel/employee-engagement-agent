# app.py
import sys
import os
from dotenv import load_dotenv
import streamlit as st
import pandas as pd
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
import re
from main import run_with_inputs

# Add the src directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
project_root = os.path.dirname(src_dir)

sys.path.insert(0, src_dir)
sys.path.insert(0, os.path.join(src_dir, 'employee_engagement_agent'))

# Load environment variables
load_dotenv()

def parse_crew_result(result):
    """
    Parse the crew result and extract the content properly.
    """
    try:
        # If result is a CrewAI result object, get its content
        if hasattr(result, 'raw'):
            content = result.raw
        elif hasattr(result, 'content'):
            content = result.content
        elif hasattr(result, 'text'):
            content = result.text
        elif hasattr(result, '__str__'):
            content = str(result)
        else:
            content = result
        
        # Clean up the content if it's a string
        if isinstance(content, str):
            # Remove any JSON wrapper if present
            content = content.strip()
            if content.startswith('```') and content.endswith('```'):
                # Remove code block markers
                lines = content.split('\n')
                if lines[0].startswith('```'):
                    lines = lines[1:]
                if lines[-1].startswith('```'):
                    lines = lines[:-1]
                content = '\n'.join(lines)
            
            # If it looks like JSON, try to extract just the markdown content
            if content.startswith('{') and '"content"' in content:
                try:
                    import json
                    parsed = json.loads(content)
                    if 'content' in parsed:
                        content = parsed['content']
                except:
                    pass
        
        return content
        
    except Exception as e:
        print(f"Error parsing result: {e}")
        return str(result)

def format_markdown_for_display(content):
    """
    Clean and format markdown content for better Streamlit display.
    """
    if not isinstance(content, str):
        return str(content)
    
    # Clean up common markdown issues
    content = content.strip()
    
    # Fix common formatting issues
    content = re.sub(r'\*\*\*([^*]+)\*\*\*', r'**\1**', content)  # Convert *** to **
    content = re.sub(r'\n{3,}', '\n\n', content)  # Reduce excessive line breaks
    
    # Ensure proper spacing around headers
    content = re.sub(r'\n(#{1,6}[^#\n]+)\n', r'\n\n\1\n\n', content)
    
    return content

def create_pdf_from_markdown(markdown_content):
    """
    Create a PDF from markdown content using ReportLab.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=(8.5*inch, 11*inch), topMargin=1*inch)
    styles = getSampleStyleSheet()
    story = []
    
    # Split content into lines
    lines = markdown_content.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            story.append(Spacer(1, 6))
            continue
            
        # Handle different markdown elements
        if line.startswith('# '):
            # Main title
            title = line[2:].strip()
            story.append(Paragraph(f"<b><font size=18>{title}</font></b>", styles["Title"]))
            story.append(Spacer(1, 12))
            
        elif line.startswith('## '):
            # Section header
            header = line[3:].strip()
            story.append(Spacer(1, 12))
            story.append(Paragraph(f"<b><font size=14>{header}</font></b>", styles["Heading2"]))
            story.append(Spacer(1, 6))
            
        elif line.startswith('### '):
            # Subsection header
            header = line[4:].strip()
            story.append(Spacer(1, 8))
            story.append(Paragraph(f"<b><font size=12>{header}</font></b>", styles["Heading3"]))
            story.append(Spacer(1, 4))
            
        elif line.startswith('- ') or line.startswith('* '):
            # Bullet point
            bullet_text = line[2:].strip()
            # Handle bold text in bullets
            bullet_text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', bullet_text)
            story.append(Paragraph(f"• {bullet_text}", styles["Normal"]))
            story.append(Spacer(1, 3))
            
        elif line.startswith('**') and line.endswith('**'):
            # Bold paragraph
            bold_text = line[2:-2].strip()
            story.append(Paragraph(f"<b>{bold_text}</b>", styles["Normal"]))
            story.append(Spacer(1, 6))
            
        elif line.strip():
            # Regular paragraph
            # Handle inline bold text
            line = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', line)
            story.append(Paragraph(line, styles["Normal"]))
            story.append(Spacer(1, 4))
    
    # Build the PDF
    doc.build(story)
    buffer.seek(0)
    return buffer

def validate_survey_data(df):
    """Validate and provide suggestions for survey data"""
    suggestions = []
    warnings = []
    
    if df.empty:
        warnings.append("The uploaded file appears to be empty.")
        return warnings, suggestions
    
    # Check for common survey columns
    common_rating_keywords = ['rating', 'score', 'satisfaction', 'engagement', 'scale', 'level']
    common_text_keywords = ['comment', 'feedback', 'suggestion', 'text', 'open', 'remarks']
    
    rating_cols = [col for col in df.columns if any(keyword in col.lower() for keyword in common_rating_keywords)]
    text_cols = [col for col in df.columns if any(keyword in col.lower() for keyword in common_text_keywords)]
    
    if not rating_cols and not text_cols:
        warnings.append("No obvious rating or feedback columns detected. The analysis may be limited.")
        suggestions.append("Consider including columns like 'engagement_rating', 'job_satisfaction', or 'feedback'")
    
    if not text_cols:
        suggestions.append("Consider adding open-text feedback columns for richer insights")
    
    if not rating_cols:
        suggestions.append("Consider adding rating/scale columns for quantitative analysis")
    
    # Check for missing data
    missing_percentage = (df.isnull().sum() / len(df) * 100).round(2)
    high_missing = missing_percentage[missing_percentage > 50]
    
    if not high_missing.empty:
        warnings.append(f"Some columns have high missing data: {dict(high_missing)}")
    
    return warnings, suggestions

st.set_page_config(page_title="Employee Engagement Agent Crew", layout="wide")
st.title("🌱 Employee Engagement Agent Crew")

# Add information section
with st.expander("📋 How to Use This Tool"):
    st.markdown("""
    **Step 1:** Upload your employee survey data (CSV or Excel format)
    
    **Step 2:** Review the data preview to ensure it loaded correctly
    
    **Step 3:** Click "Analyze Engagement" to generate insights
    
    **Recommended Survey Columns:**
    - Employee ID or identifier
    - Rating/scale questions (e.g., job_satisfaction, engagement_rating)
    - Open-text feedback (e.g., comments, suggestions, feedback)
    - Department or role information (optional)
    - Any other relevant survey questions
    """)

# -----------------------------
# Upload Section
# -----------------------------
st.header("📊 Upload Employee Survey Data")
uploaded_file = st.file_uploader(
    "Upload Survey Data (CSV or Excel)", 
    type=["csv", "xlsx"],
    help="Upload your employee survey responses in CSV or Excel format"
)

report_format = st.selectbox("Download report format:", ["Markdown", "PDF"])

# Display sample data format
if not uploaded_file:
    with st.expander("📝 Sample Data Format"):
        sample_data = pd.DataFrame({
            'employee_id': ['EMP001', 'EMP002', 'EMP003'],
            'department': ['HR', 'Engineering', 'Marketing'],
            'job_satisfaction': [7, 9, 6],
            'engagement_rating': [8, 9, 5],
            'work_life_balance': [6, 7, 4],
            'feedback': [
                'Good work environment but need more recognition',
                'Love the team and growth opportunities',
                'Workload is overwhelming, need better support'
            ]
        })
        st.dataframe(sample_data)
        st.caption("Example of properly formatted survey data")

# -----------------------------
# Data Processing and Validation
# -----------------------------
survey_df = None
if uploaded_file:
    try:
        # Load survey data
        if uploaded_file.name.endswith(".csv"):
            survey_df = pd.read_csv(uploaded_file)
        else:
            survey_df = pd.read_excel(uploaded_file)
        
        st.success(f"✅ File uploaded successfully! Found {len(survey_df)} survey responses.")
        
        # Validate data
        warnings, suggestions = validate_survey_data(survey_df)
        
        if warnings:
            for warning in warnings:
                st.warning(f"⚠️ {warning}")
        
        if suggestions:
            with st.expander("💡 Data Improvement Suggestions"):
                for suggestion in suggestions:
                    st.info(f"💡 {suggestion}")
        
        # Display data preview
        st.subheader("📋 Survey Data Preview")
        
        # Show basic info
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Responses", len(survey_df))
        with col2:
            st.metric("Number of Columns", len(survey_df.columns))
        with col3:
            missing_data = survey_df.isnull().sum().sum()
            st.metric("Missing Values", missing_data)
        
        # Show data preview
        st.dataframe(survey_df.head(10))
        
        # Show column information
        with st.expander("📊 Column Information"):
            col_info = pd.DataFrame({
                'Column': survey_df.columns,
                'Data Type': survey_df.dtypes,
                'Non-Null Count': survey_df.count(),
                'Missing %': (survey_df.isnull().sum() / len(survey_df) * 100).round(2)
            })
            st.dataframe(col_info)
            
    except Exception as e:
        st.error(f"❌ Error reading file: {e}")
        st.info("Please ensure your file is a valid CSV or Excel file with proper formatting.")
        survey_df = None

# -----------------------------
# Run Crew
# -----------------------------
if st.button("🚀 Analyze Engagement", disabled=survey_df is None):
    if survey_df is None:
        st.warning("Please upload a valid survey file first.")
    else:
        with st.spinner("🤖 AI agents are analyzing your survey data..."):
            
            # Show progress
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            try:
                # Prepare inputs for Crew
                status_text.text("📊 Preparing survey data for analysis...")
                progress_bar.progress(25)
                
                inputs = {"survey_data": survey_df.to_dict(orient="records")}
                
                status_text.text("🔍 Analyzing employee sentiment and themes...")
                progress_bar.progress(50)
                
                # Run the analysis
                raw_result = run_with_inputs(inputs)
                
                status_text.text("💡 Generating engagement insights...")
                progress_bar.progress(75)
                
                # Parse and format the result
                insights = parse_crew_result(raw_result)
                formatted_insights = format_markdown_for_display(insights)
                
                status_text.text("📋 Creating final report...")
                progress_bar.progress(100)
                
                # Clear progress indicators
                progress_bar.empty()
                status_text.empty()
                
                if formatted_insights:
                    st.success("✅ Engagement Analysis Complete!")

                    # Display the formatted report
                    st.markdown("---")
                    st.markdown("## 📊 Employee Engagement Analysis Report")
                    
                    # Display the main content
                    st.markdown(formatted_insights, unsafe_allow_html=True)
                    
                    st.markdown("---")

                    # Download options
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        # Markdown download
                        st.download_button(
                            label="⬇️ Download Report (Markdown)",
                            data=formatted_insights,
                            file_name=f"engagement_report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.md",
                            mime="text/markdown",
                            use_container_width=True
                        )
                    
                    with col2:
                        # PDF download
                        if report_format == "PDF":
                            try:
                                pdf_buffer = create_pdf_from_markdown(formatted_insights)
                                
                                st.download_button(
                                    label="⬇️ Download Report (PDF)",
                                    data=pdf_buffer,
                                    file_name=f"engagement_report_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                                    mime="application/pdf",
                                    use_container_width=True
                                )
                            except Exception as e:
                                st.error(f"Error generating PDF: {e}")
                                st.info("PDF generation failed, but you can still download as Markdown")
                        else:
                            st.info("Select 'PDF' format above to enable PDF download")
                else:
                    st.error("❌ Failed to generate engagement report")
                    st.info("The analysis may have failed. Please check your data and try again.")
                    
            except Exception as e:
                progress_bar.empty()
                status_text.empty()
                st.error(f"❌ Analysis failed: {str(e)}")
                st.info("Please check your data format and try again.")
                
                # Show debug information
                with st.expander("🔍 Debug Information"):
                    st.write(f"Error details: {e}")
                    if survey_df is not None:
                        st.write(f"Survey data shape: {survey_df.shape}")
                        st.write(f"Survey columns: {list(survey_df.columns)}")
                    st.write("Raw result type:", type(raw_result))
                    st.write("Raw result preview:", str(raw_result)[:500] + "..." if len(str(raw_result)) > 500 else str(raw_result))

# -----------------------------
# Additional Information
# -----------------------------
st.markdown("---")
st.markdown("### 💡 Tips for Better Results")
st.markdown("""
- **Include both quantitative and qualitative data** (ratings + text feedback)
- **Use clear column names** that describe what each question measures
- **Ensure consistent data formatting** (e.g., 1-10 scale for all ratings)
- **Include department/role information** for more detailed insights
- **Remove any personally identifiable information** before uploading
""")

# Footer
st.markdown("---")
st.markdown("*Employee Engagement Agent - Powered by CrewAI & Advanced AI Analysis*")