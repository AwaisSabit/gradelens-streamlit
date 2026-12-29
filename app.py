"""GradeLens - exam-results analytics."""
import streamlit as st

st.set_page_config(page_title="GradeLens", page_icon="🎓", layout="wide")


def main() -> None:
    st.title("🎓 GradeLens")
    st.caption("Exam-results analytics for schools and colleges.")


if __name__ == "__main__":
    main()
