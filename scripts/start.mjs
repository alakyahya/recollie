// `pnpm start`: the service in this window, on Windows, macOS and Linux. For trying things out; it does not come back when it is closed.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const python = join(root, '.venv', ...(process.platform === 'win32' ? ['Scripts', 'python.exe'] : ['bin', 'python']));
if (!existsSync(python)) {
  console.error('Python is not ready yet: run install.bat or install.sh first.');
  process.exit(1);
}
const service = spawn(python, [join(root, 'scripts', 'run_server.py')], { cwd: root, stdio: 'inherit' });
for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => service.kill(signal));
service.on('exit', (code) => process.exit(code ?? 1));
