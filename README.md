# Batch LLM Jobs

Durably runs prompts with retries and schema validation for large batch jobs

## Dependencies

Uses Python3.9 and jsonschema

For LLM, Ollama and qwen3:8b

## Queue tasks 

**Example** 

```python
def get_movie_task() -> Task:
    movies_schema = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "genre": {"type": "string"}
            },
            "required": ["name", "genre"],
            "additionalProperties": False
        },
        "additionalItems": False
    }

    return Task(
        name="generate_movie_names",
        schema=movies_schema,
        prompt="""
Generate a JSON array of exactly 10 movies. 

Instructions:
1. Each element must be an object with exactly two keys: "name" and "genre".
2. Do not include any extra fields, comments, or explanations.
3. The array must contain exactly 10 objects—no more, no less.
4. The output must be valid JSON.
5. Follow this format exactly: [{"name": "Inception", "genre": "Sci-Fi"}].

Output only the JSON array.
"""
    )



queue = TaskQueue()
queue.queue_tasks([get_movie_task()])
while queue.process_next_task():
    pass  # Returns False if there are no more tasks
```

## UI

Can't be ran concurrently with processing job
```sh
open ui/index.html
python3 backend/server.py
```

## Cleanup

Just delete the `work_queue.db` file and rerun

## Another example


```python
from llm_task_queue import Task, TaskQueue

def describe_movie_task(task_name: str, movie_name: str, genre: str) -> Task:
    movie_schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "description": {"type": "string"}
        },
        "required": ["name", "description"],
        "additionalProperties": False
    }

    return Task(
        name=task_name,
        schema=movie_schema,
        prompt=f"""
Generate a JSON object describing a single movie.

Instructions:
1. The object must have exactly two keys: "name" and "description".
2. "name" should be the title of the movie, e.g., "{movie_name}".
3. "description" should be a short description of the movie's plot or theme.
4. Do not include any extra fields, comments, or explanations.
5. The output must be valid JSON.

Example output:
{{
    "name": "{movie_name}",
    "description": "A {genre} movie about ..."
}}

Output only the JSON object.
"""
    )




queue = TaskQueue()

movies = [
    {
        "name": "Inception",
        "genre": "Sci-Fi"
    },
    {
        "name": "The Dark Knight",
        "genre": "Action"
    },
    {
        "name": "Titanic",
        "genre": "Romance"
    }
]
tasks = [describe_movie_task("movie-"+m["name"], m["name"], m["genre"]) for m in movies]
queue.queue_tasks(tasks)
while queue.process_next_task():
    pass  # Returns False if there are no more tasks
```

![](readme/example.png)
