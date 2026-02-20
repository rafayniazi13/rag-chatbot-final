#!/bin/bash

echo "Starting Streamlit UI..."
echo ""
echo "Make sure API is running first: ./run.sh"
echo ""

streamlit run streamlit_app.py --server.port 8501
