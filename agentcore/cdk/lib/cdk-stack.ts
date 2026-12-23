import * as fs from 'fs';
import * as path from 'path';
import { AgentCoreApplication, type AgentCoreApplicationProps } from '@aws/agentcore-cdk';
import { Stack, type StackProps } from 'aws-cdk-lib';
import { Construct } from 'constructs';

export interface AgentCoreStackProps extends StackProps {
  /** Props for the AgentCore application, produced by transformAgentCoreJson from agentcore/agentcore.json. */
  application: AgentCoreApplicationProps;
}

function cleanKey(value: string): string {
  return value.trim().replace(/^['"]|['"]$/g, '').replace(/[\x00-\x1F\x7F\uFEFF]/g, '').trim();
}

function readEnvFile(filePath: string): string {
  const raw = fs.readFileSync(filePath);
  if (raw.length >= 2 && raw[0] === 0xff && raw[1] === 0xfe) {
    return raw.toString('utf16le').replace(/^\uFEFF/, '');
  }
  if (raw.length >= 2 && raw[0] === 0xfe && raw[1] === 0xff) {
    const swapped = Buffer.from(raw.subarray(2));
    swapped.swap16();
    return swapped.toString('utf16le');
  }
  return raw.toString('utf8').replace(/^\uFEFF/, '');
}

function readLocalGeminiApiKey(): string | undefined {
  if (process.env.GEMINI_API_KEY) {
    const fromEnv = cleanKey(process.env.GEMINI_API_KEY);
    if (fromEnv) return fromEnv;
  }
  const projectRoot = path.resolve(__dirname, '..', '..', '..');
  for (const rel of [
    path.join('agentcore', '.env.local'),
    '.env.local',
    '.env',
    path.join('app', 'agent', '.env.local'),
    path.join('app', 'agent', '.env'),
  ]) {
    const filePath = path.join(projectRoot, rel);
    if (!fs.existsSync(filePath)) continue;
    const lines = readEnvFile(filePath).split(/\r?\n/);
    for (const raw of lines) {
      const line = raw.trim();
      if (!line || line.startsWith('#')) continue;
      const idx = line.indexOf('=');
      if (idx === -1) continue;
      const key = line.slice(0, idx).trim();
      if (key === 'GEMINI_API_KEY') {
        const val = cleanKey(line.slice(idx + 1));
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