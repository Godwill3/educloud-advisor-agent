import * as fs from 'fs';
import * as path from 'path';
import { AgentCoreApplication, type AgentCoreApplicationProps } from '@aws/agentcore-cdk';
import { Stack, type StackProps } from 'aws-cdk-lib';
import { Construct } from 'constructs';

export interface AgentCoreStackProps extends StackProps {
  /** Props for the AgentCore application, produced by transformAgentCoreJson from agentcore/agentcore.json. */
  application: AgentCoreApplicationProps;
}

function readLocalGeminiApiKey(): string | undefined {
  if (process.env.GEMINI_API_KEY) {
    return process.env.GEMINI_API_KEY;
  }
  const projectRoot = path.resolve(__dirname, '..', '..', '..');
  for (const rel of ['.env.local', '.env', path.join('app', 'agent', '.env.local'), path.join('app', 'agent', '.env')]) {
    const filePath = path.join(projectRoot, rel);
    if (!fs.existsSync(filePath)) continue;
    const lines = fs.readFileSync(filePath, 'utf8').split(/\r?\n/);
    for (const raw of lines) {
      const line = raw.trim();
      if (!line || line.startsWith('#')) continue;
      const idx = line.indexOf('=');
      if (idx === -1) continue;
      const key = line.slice(0, idx).trim();
      if (key === 'GEMINI_API_KEY') {
        const val = line.slice(idx + 1).trim().replace(/^['"]|['"]$/g, '');
        if (val) return val;
      }
    }
  }
  return undefined;
}

/**
 * The stack the AgentCore CLI deploys. Everything declared in agentcore/agentcore.json is
 * created by the AgentCoreApplication construct. Add your own resources below it and wire
 * them to your runtimes and harnesses through the application's accessors.
 */
export class AgentCoreStack extends Stack {
  public readonly application: AgentCoreApplication;

  constructor(scope: Construct, id: string, props: AgentCoreStackProps) {
    super(scope, id, props);
    this.application = new AgentCoreApplication(this, 'Application', props.application);

    // Pass GEMINI_API_KEY from the local deploy environment (or ignored .env/.env.local)
    // into the deployed AgentCore runtime without hardcoding any secret in source control.
    const geminiApiKey = readLocalGeminiApiKey();
    if (geminiApiKey) {
      this.application.runtime('agent').addEnvironmentVariable('GEMINI_API_KEY', geminiApiKey);
    }
  }
}
