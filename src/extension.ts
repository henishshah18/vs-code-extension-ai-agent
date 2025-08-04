// import * as vscode from 'vscode';
// import * as path from 'path';
// import { ChildProcessWithoutNullStreams, spawn } from 'child_process'; // Import spawn

// // Keep track of the panel and the python process
// let currentPanel: vscode.WebviewPanel | undefined;
// let pythonProcess: ChildProcessWithoutNullStreams | undefined;

// export function activate(context: vscode.ExtensionContext) {
//   console.log('--- Extension "vs-code-agent" is now active! ---');

//   // Register the command to start the agent
//   let startAgentCommand = vscode.commands.registerCommand('vs-code-agent.startAgent', () => {
//     // If the panel already exists, just reveal it.
//     if (currentPanel) {
//       currentPanel.reveal(vscode.ViewColumn.Two);
//       return;
//     }

//     // Otherwise, create a new webview panel.
//     currentPanel = vscode.window.createWebviewPanel(
//       'chatAgent',
//       'AI Assistant',
//       vscode.ViewColumn.Two,
//       {
//         enableScripts: true,
//         localResourceRoots: [vscode.Uri.joinPath(context.extensionUri, 'src', 'webview')],
//         retainContextWhenHidden: true
//       }
//     );

//     // Set the HTML content for the webview
//     currentPanel.webview.html = getWebviewContent(context, currentPanel.webview);

//     // --- START OF PYTHON BACKEND LAUNCH ---
//     // Get the path to the python interpreter from VS Code settings
//     //const pythonPath = vscode.workspace.getConfiguration('python').get<string>('defaultInterpreterPath') || 'python';
//     const pythonPath = path.join(context.extensionPath, '.venv', 'bin', 'python');
//     const scriptPath = path.join(context.extensionPath, 'python_backend', 'main.py');
//     console.log(`EXTENSION: Using Python at: ${pythonPath}`);
//     console.log(`EXTENSION: Running script at: ${scriptPath}`);

//     // Spawn the Python process
//     pythonProcess = spawn(pythonPath, ['-m', 'python_backend.main'], {
//       // Set the working directory to the extension's root.
//       cwd: context.extensionPath
//     });

//     // --- Listen for data from the Python script's stdout ---
//     pythonProcess.stdout.on('data', (data) => {
//       const messageString = data.toString().trim();
//       console.log(`EXTENSION: Received from Python stdout: ${messageString}`);
//       try {
//         // The python script sends JSON strings. Parse them and relay to the webview.
//         const message = JSON.parse(messageString);
//         currentPanel?.webview.postMessage(message);
//       } catch (e) {
//         console.error(`EXTENSION: Failed to parse JSON from Python: ${e}. Raw data: ${messageString}`);
//       }
//     });

//     // --- Listen for errors from the Python script's stderr ---
//     // Your Python script is configured to send all logs to stderr.
//     pythonProcess.stderr.on('data', (data) => {
//       // These are just logs, not necessarily errors. We'll log them to the Debug Console.
//       console.log(`PYTHON LOG: ${data.toString().trim()}`);
//     });

//     // --- Handle Python process exit ---
//     pythonProcess.on('close', (code) => {
//       console.error(`EXTENSION: Python process exited with code ${code}`);
//       vscode.window.showErrorMessage(`AI Assistant backend stopped (Code: ${code}). Please restart the chat.`);
//       // Clear the process variable so we know it's gone
//       pythonProcess = undefined;
//     });
//     // --- END OF PYTHON BACKEND LAUNCH ---


//     // --- Handle messages from the webview ---
//     currentPanel.webview.onDidReceiveMessage(
//       message => {
//         console.log(`EXTENSION: Received message from webview:`, message);
//         if (message.command === 'sendMessage') {
//           if (pythonProcess) {
//             // This is where we send the user's message to the Python script
//             const payload = {
//               command: 'process_message',
//               text: message.text
//             };
//             // Write the JSON payload to the Python process's stdin
//             pythonProcess.stdin.write(JSON.stringify(payload) + '\n');
//             console.log(`EXTENSION: Sent to Python stdin: ${JSON.stringify(payload)}`);
//           } else {
//             vscode.window.showErrorMessage('AI Assistant backend is not running.');
//           }
//         }
//       },
//       undefined,
//       context.subscriptions
//     );

//     // When the panel is closed, kill the Python process and reset our references
//     currentPanel.onDidDispose(() => {
//       if (pythonProcess) {
//         pythonProcess.kill();
//         pythonProcess = undefined;
//       }
//       currentPanel = undefined;
//     }, null, context.subscriptions);
//   });

//   context.subscriptions.push(startAgentCommand);
// }

// /**
//  * Generates the HTML content for the webview panel. (This function remains the same)
//  */
// function getWebviewContent(context: vscode.ExtensionContext, webview: vscode.Webview): string {
//   const getWebviewUri = (filePath: string) => {
//     const localPath = vscode.Uri.joinPath(context.extensionUri, 'src', 'webview', filePath);
//     return webview.asWebviewUri(localPath);
//   };
//   const scriptUri = getWebviewUri('chat.js');
//   const styleUri = getWebviewUri('chat.css');

//   return `<!DOCTYPE html>
//           <html lang="en">
//           <head>
//               <meta charset="UTF-8">
//               <meta name="viewport" content="width=device-width, initial-scale=1.0">
//               <title>AI Assistant</title>
//               <link href="${styleUri}" rel="stylesheet">
//           </head>
//           <body>
//               <div id="chat-container">
//                   <div id="messages"></div>
//                   <div id="input-area">
//                       <textarea id="chat-input" placeholder="Ask me anything..." rows="1"></textarea>
//                       <button id="send-button">Send</button>
//                   </div>
//               </div>
//               <script src="${scriptUri}"></script>
//           </body>
//           </html>`;
// }

// // Kill the python process when the extension is deactivated
// export function deactivate() {
//   if (pythonProcess) {
//     pythonProcess.kill();
//   }
// }

import * as vscode from 'vscode';
import * as path from 'path';
import { ChildProcessWithoutNullStreams, spawn } from 'child_process';

let currentPanel: vscode.WebviewPanel | undefined;
let pythonProcess: ChildProcessWithoutNullStreams | undefined;

export function activate(context: vscode.ExtensionContext) {
  console.log('--- Extension "vs-code-agent" is now active! ---');

  let startAgentCommand = vscode.commands.registerCommand('vs-code-agent.startAgent', () => {
    if (currentPanel) {
      currentPanel.reveal(vscode.ViewColumn.Two);
      return;
    }

    currentPanel = vscode.window.createWebviewPanel(
      'chatAgent', 'AI Assistant', vscode.ViewColumn.Two, {
        enableScripts: true,
        localResourceRoots: [vscode.Uri.joinPath(context.extensionUri, 'src', 'webview')],
        retainContextWhenHidden: true
      }
    );

    currentPanel.webview.html = getWebviewContent(context, currentPanel.webview);

    // --- START OF FULLY LOGGED PYTHON LAUNCH ---
    const pythonPath = path.join(context.extensionPath, '.venv', 'bin', 'python');
    const modulePath = 'python_backend.main';
    console.log(`EXTENSION: Attempting to spawn Python process.`);
    console.log(`EXTENSION: Executable: ${pythonPath}`);
    console.log(`EXTENSION: Arguments: ['-m', '${modulePath}']`);
    console.log(`EXTENSION: Working Directory: ${context.extensionPath}`);

    // Spawn the Python process
    pythonProcess = spawn(pythonPath, ['-m', modulePath], {
      cwd: context.extensionPath,
      stdio: ['pipe', 'pipe', 'pipe']
    });

    // --- ADDING ALL POSSIBLE EVENT LISTENERS ---

    // Fires when the process has been successfully spawned.
    pythonProcess.on('spawn', () => {
      console.log('EVENT: "spawn" - Python process has been successfully spawned.');
    });

    // Fires if the process could not be spawned, or was killed.
    pythonProcess.on('error', (err) => {
      console.error('EVENT: "error" - An error occurred in the Python process.', err);
      vscode.window.showErrorMessage(`Failed to start AI backend: ${err.message}`);
    });

    // Fires when the process exits.
    pythonProcess.on('exit', (code, signal) => {
      console.log(`EVENT: "exit" - Python process exited with code: ${code}, signal: ${signal}`);
    });

    // Fires when all stdio streams have been closed.
    pythonProcess.on('close', (code) => {
      console.error(`EVENT: "close" - Python process streams closed. Exit code: ${code}`);
      if (code !== 0) {
        vscode.window.showErrorMessage(`AI Assistant backend stopped unexpectedly (Code: ${code}).`);
      }
      pythonProcess = undefined; // Clear the process variable
    });

    // --- REGULAR DATA LISTENERS ---

    let buffer = '';
    pythonProcess.stdout.on('data', (data) => {
      buffer += data.toString();
      let lines = buffer.split('\n');
      for (let i = 0; i < lines.length - 1; i++) {
        const line = lines[i].trim();
        if (line) {
          console.log(`STDOUT: ${line}`);
          try {
            const message = JSON.parse(line);
            currentPanel?.webview.postMessage(message);
          } catch (e) {
            console.error(`EXTENSION: Failed to parse JSON from Python: ${e}. Raw line: ${line}`);
          }
        }
      }
      buffer = lines[lines.length - 1];
    });

    pythonProcess.stderr.on('data', (data) => {
      console.log(`STDERR: ${data.toString().trim()}`);
    });


    // --- WEBVIEW MESSAGE HANDLER ---
    currentPanel.webview.onDidReceiveMessage(
      message => {
        if (message.command === 'sendMessage') {
          if (pythonProcess) {
            const payload = { command: 'process_message', text: message.text };
            pythonProcess.stdin.write(JSON.stringify(payload) + '\n');
            console.log(`EXTENSION: Sent to Python stdin: ${JSON.stringify(payload)}`);
          } else {
            vscode.window.showErrorMessage('AI Assistant backend is not running.');
          }
        }
      },
      undefined,
      context.subscriptions
    );

    currentPanel.onDidDispose(() => {
      if (pythonProcess) {
        pythonProcess.kill();
      }
      pythonProcess = undefined;
      currentPanel = undefined;
    }, null, context.subscriptions);
  });

  context.subscriptions.push(startAgentCommand);
}

// ... getWebviewContent and deactivate functions remain the same ...
function getWebviewContent(context: vscode.ExtensionContext, webview: vscode.Webview): string {
  const getWebviewUri = (filePath: string) => {
    const localPath = vscode.Uri.joinPath(context.extensionUri, 'src', 'webview', filePath);
    return webview.asWebviewUri(localPath);
  };
  const scriptUri = getWebviewUri('chat.js');
  const styleUri = getWebviewUri('chat.css');

  return `<!DOCTYPE html>
          <html lang="en">
          <head>
              <meta charset="UTF-8">
              <meta name="viewport" content="width=device-width, initial-scale=1.0">
              <title>AI Assistant</title>
              <link href="${styleUri}" rel="stylesheet">
          </head>
          <body>
              <div id="chat-container">
                  <div id="messages"></div>
                  <div id="input-area">
                      <textarea id="chat-input" placeholder="Ask me anything..." rows="1"></textarea>
                      <button id="send-button">Send</button>
                  </div>
              </div>
              <script src="${scriptUri}"></script>
          </body>
          </html>`;
}

export function deactivate() {
  if (pythonProcess) {
    pythonProcess.kill();
  }
}