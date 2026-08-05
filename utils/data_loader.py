"""CSV 로더 - @st.cache_data 캐싱, 없으면 None"""
import os
import streamlit as st
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


@st.cache_data
def load_csv(relative_path):
    full_path = os.path.join(DATA_DIR, relative_path)
    if not os.path.exists(full_path):
        return None
    return pd.read_csv(full_path)


def optional(relative_path):
    """없어도 화면이 죽지 않는 보조 데이터"""
    return load_csv(relative_path)


def require_data(df, export_hint):
    if df is None:
        st.warning(f"데이터가 아직 없습니다. {export_hint}")
        st.stop()
    return True
