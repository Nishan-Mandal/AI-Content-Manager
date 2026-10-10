import sys
from pathlib import Path

# Add 'backend' folder to Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.agents.graph import blog_graph

print(blog_graph.get_graph().draw_ascii())

