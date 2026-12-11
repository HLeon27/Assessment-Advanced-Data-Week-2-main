"""Start the API: python run.py"""
from app.api import app

if __name__ == "__main__":
    app.run(debug=True, port=5000)
