function copyToClipboard(text) {
    navigator.clipboard.writeText(text)
        .then(() => console.log('Output copied to clipboard!'))
        .catch(err => alert('Failed to copy: ' + err));
}

function downloadSuccessfulAttempts(tasks) {
    const result = {};

    tasks.forEach(task => {
        const successfulAttempts = task.attempts
            .filter(a => a.status === "SUCCESS")
            .sort((a, b) => b.attempted_at - a.attempted_at);

        if (successfulAttempts.length) {
            result[task.task_name] = JSON.parse(successfulAttempts[0].output);
        }
    });

    const blob = new Blob([JSON.stringify(result, null, 4)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'successful_attempts.json';
    a.click();
    URL.revokeObjectURL(url);
}

async function archiveTask(taskName) {
    try {
        const res = await fetch(`http://localhost:8000/archive_task?task_name=${encodeURIComponent(taskName)}`);
        const result = await res.json();
        if (res.ok) {
            location.reload()
        } else {
            alert(`Failed to archive task: ${result.error}`);
        }
    } catch (err) {
        alert('Error archiving task: ' + err);
    }
}

async function fetchTasks() {
    try {
        const res = await fetch('http://localhost:8000/query_tasks');
        const tasks = await res.json();

        const container = document.getElementById('tasks');
        container.innerHTML = '';

        if (!tasks.length) {
            container.textContent = 'No tasks found.';
            return;
        }

        const downloadBtn = document.createElement('button');
        downloadBtn.textContent = 'Download All Successful Attempts';
        downloadBtn.onclick = () => downloadSuccessfulAttempts(tasks);
        container.appendChild(downloadBtn);

        tasks.forEach(task => {
            const taskDiv = document.createElement('div');
            taskDiv.className = 'task';

            const taskTitle = document.createElement('h2');
            taskTitle.textContent = `${task.task_name} (Status: ${task.status}, Retries: ${task.retries})`;
            taskDiv.appendChild(taskTitle);

            const archiveBtn = document.createElement('button');
            archiveBtn.textContent = 'Archive Task';
            archiveBtn.onclick = () => archiveTask(task.task_name);
            taskDiv.appendChild(archiveBtn);

            const promptPara = document.createElement('pre');
            promptPara.textContent = `Prompt: ${task.prompt}`;
            taskDiv.appendChild(promptPara);

            const schemaPara = document.createElement('pre');
            schemaPara.textContent = `Schema: ${JSON.stringify(task.schema, null, 2)}`;
            taskDiv.appendChild(schemaPara);

            if (task.attempts.length) {
                const attemptsTitle = document.createElement('h3');
                attemptsTitle.textContent = 'Attempts:';
                taskDiv.appendChild(attemptsTitle);

                task.attempts.sort((a, b) => b.attempted_at - a.attempted_at);

                task.attempts.forEach(a => {
                    const attemptDiv = document.createElement('div');
                    attemptDiv.className = 'attempt';

                    const outputStr = a.output ? JSON.stringify(JSON.parse(a.output), null, 4) : 'N/A';

                    attemptDiv.innerHTML = `
                        <div>Status: <span class="status-${a.status.toLowerCase()}">${a.status}</span></div>
                        <div>Output: <pre>${outputStr}</pre></div>
                        <div>Reason: ${a.reason || 'N/A'}</div>
                        <div>Attempted At: ${new Date(a.attempted_at).toLocaleString()}</div>
                        <div>Duration: ${Math.round(a.duration)} ms</div>
                    `;

                    if (a.output) {
                        const copy = document.createElement("button");
                        copy.textContent = "Copy Output to Clipboard";
                        copy.onclick = () => copyToClipboard(outputStr);
                        attemptDiv.appendChild(copy);
                    }

                    taskDiv.appendChild(attemptDiv);
                });
            }

            container.appendChild(taskDiv);
        });
    } catch (err) {
        document.getElementById('tasks').textContent = 'Failed to fetch tasks: ' + err;
    }
}

fetchTasks();
