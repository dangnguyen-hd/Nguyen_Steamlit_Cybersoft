import streamlit as st
import pandas as pd
import openai
import matplotlib.pyplot as plt  # Sửa 1: Import đúng pyplot
import seaborn as sns

st.set_page_config(
    page_title="Ask your CSV",
    page_icon="📊",
    layout="wide"
)

# Initialize OpenAI Client
client = openai.OpenAI(api_key=st.secrets["OPENAI_API_KEY"])

# Session state initialization (Sửa 2: Đồng nhất tên biến 'messages')
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'df' not in st.session_state:
    st.session_state.df = None
if 'data_summary' not in st.session_state:
    st.session_state.data_summary = None

st.title("Ask your CSV")
st.markdown("Upload your data and ask questions in plain English!")

# Sidebar for file upload
with st.sidebar:
    st.header("Data Upload")
    uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])

    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file)
            st.session_state.df = df

            st.session_state.data_summary = {
                "shape": df.shape,
                "columns": df.columns.tolist(),
                "dtypes": df.dtypes.to_list(),
                "sample": df.head(3).to_dict(),
                "stats": df.describe().to_dict() if not df.empty else {}
            }

            st.success(f"Loaded {df.shape[0]} rows x {df.shape[1]} columns.")

            with st.expander("Preview data"):
                st.dataframe(df.head(5))

            with st.expander("Data Summary"):
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total rows", df.shape[0])
                    st.metric("Total columns", df.shape[1])
                with col2:
                    st.metric("Memory Usage", f"{df.memory_usage().sum() / 1024:.1f} KB")
                    st.metric("Missing values", df.isnull().sum().sum())
        except Exception as e:
            st.error(f"Error reading file: {e}")
            st.info("Please make sure your file is a valid CSV format")
    else:
        st.info("Upload a CSV file to start analyzing!")

# Main chat interface
if st.session_state.df is not None:
    for msg in st.session_state.messages:
        with st.chat_message(msg['role']):
            st.markdown(msg['content'])

    user_input = st.chat_input("Ask a question about your data")

    if user_input:
        st.session_state.messages.append({'role': 'user', 'content': user_input})

        with st.chat_message('user'):
            st.markdown(user_input)

        df = st.session_state.df
        if len(df) > 100:
            data_context = f"""
            Data shape: {st.session_state.data_summary['shape']},
            Columns: {', '.join(st.session_state.data_summary['columns'])},
            Data types: {st.session_state.data_summary['dtypes']},
            Sample row: {st.session_state.data_summary['sample']},
            Basic statistics: {st.session_state.data_summary['stats']}
            """
        else:
            data_context = f"""
            Full dataset:
            {df.to_string()}
            """

        system_prompt = f"""
        You are a helpful data analyst assistant.
        The user has uploaded a CSV file with the following information:
        {data_context}

        The data is loaded in a pandas Dataframe called 'df'.

        Guidelines:
        - Answer the user's question clearly and concisely.
        - If the question requires analysis, write Python code using pandas, matplotlib, or seaborn.
        - Use st.write() to display calculated tables or text outputs from Python code.
        - For visualization, always use plt.figure(figsize=(10, 6)) before plotting and include plt.tight_layout().
        - Always validate data before operations (check for nulls, data types, etc.).
        - Always add titles and labels to plots.

        When writing code:
        - Import statements are already done (pandas as pd, matplotlib.pyplot as plt, seaborn as sns, streamlit as st).
        - The dataframe is available as 'df'.
        """

        with st.chat_message("assistant"):
            with st.spinner("Analyzing your data..."):
                try:
                    # Sửa 4: Dùng model OpenAI hợp lệ
                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": system_prompt},
                            *st.session_state.messages
                        ],
                        max_completion_tokens=1500
                    )

                    reply = response.choices[0].message.content
                    st.markdown(reply)

                    # Sửa 3: Đưa khối try...except vào bên trong vòng lặp for
                    if "```python" in reply:
                        code_blocks = reply.split("```python")
                        for i in range(1, len(code_blocks)):
                            code = code_blocks[i].split("```")[0]
                            try:
                                plt.figure(figsize=(10, 6))
                                exec_globals = {
                                    'df': df,
                                    'pd': pd,
                                    'plt': plt,
                                    'sns': sns,
                                    'st': st
                                }
                                exec(code.strip(), exec_globals)

                                fig = plt.gcf()
                                if fig.get_axes():
                                    st.pyplot(fig)
                                plt.close()
                            except Exception as e:
                                st.error(f"Code execution error: {e}")

                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.error(f"Error generating response: {str(e)}")
                    st.info("Please try again or rephrase your question.")

else:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.info("Please upload a CSV file to start")
        st.markdown("### Example questions you can ask")
        st.markdown("""
- What are the main trends in my data?
- Show me a correlation matrix
- Create a bar chart of the top 10 categories
- What's the average value by month?
- Are there any outliers in the price column?
        """)