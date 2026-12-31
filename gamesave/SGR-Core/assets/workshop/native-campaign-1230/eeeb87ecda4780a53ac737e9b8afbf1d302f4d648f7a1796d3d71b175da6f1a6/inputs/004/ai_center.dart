import 'package:flutter/material.dart';
import 'narrator.dart';

// Suggestions only. Model IDs stay user-controlled, never stored with a save.
const endpoints = {
  'OpenAI': 'https://api.openai.com/v1/chat/completions',
  'Anthropic': 'https://api.anthropic.com/v1/messages',
  'xAI': '',
  'Gemini':
      'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions',
  'DeepSeek': 'https://api.deepseek.com/chat/completions',
  'OpenRouter': 'https://openrouter.ai/api/v1/chat/completions',
  'Ollama': 'http://127.0.0.1:11434/v1/chat/completions',
  'LM Studio': 'http://127.0.0.1:1234/v1/chat/completions',
  'llama.cpp': '',
  'vLLM': '',
  'Custom endpoint': '',
};

class AiCenter extends StatefulWidget {
  const AiCenter({super.key});
  @override
  State<AiCenter> createState() => _AiCenter();
}

class _AiCenter extends State<AiCenter> {
  String provider = endpoints.keys.first;
  late final endpoint = TextEditingController(text: endpoints[provider]);
  final model = TextEditingController();
  final secret = TextEditingController();
  bool checking = false;
  String? result;

  @override
  void dispose() {
    endpoint.dispose();
    model.dispose();
    secret.dispose();
    super.dispose();
  }

  Narrator _client() => Narrator(
      endpoint: Uri.parse(endpoint.text.trim()),
      model: model.text.trim(),
      key: secret.text.trim(),
      provider: provider);

  void _use() {
    try {
      final client = _client();
      Navigator.pop(context, client);
    } catch (_) {
      setState(() => result =
          'Check the full endpoint and model. Use HTTPS for remote servers and keys.');
    }
  }

  Future<void> _probe() async {
    setState(() {
      checking = true;
      result = null;
    });
    String message;
    try {
      await _client().probe();
      message = 'Received a valid test reply. No campaign data sent.';
    } catch (_) {
      message =
          'Test failed. Check the server, model, key and response format.';
    }
    if (mounted)
      setState(() {
        checking = false;
        result = message;
      });
  }

  void _reset(String _) {
    if (result != null) setState(() => result = null);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('AI Linking Center')),
      body: SafeArea(
          child: Center(
              child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 620),
                  child: ListView(padding: const EdgeInsets.all(20), children: [
                    const Text('Choose your narrator',
                        style: TextStyle(
                            fontSize: 23, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 10),
                    const Text(
                        'Your campaign stays on this device. Story requests share selected scene, character and contact details with your server. A relay or provider may keep requests.'),
                    const SizedBox(height: 20),
                    DropdownButtonFormField<String>(
                        initialValue: provider,
                        isExpanded: true,
                        decoration:
                            const InputDecoration(labelText: 'Provider'),
                        items: [
                          for (final p in endpoints.keys)
                            DropdownMenuItem(value: p, child: Text(p))
                        ],
                        onChanged: checking
                            ? null
                            : (value) {
                                if (value == null || value == provider) return;
                                setState(() {
                                  provider = value;
                                  endpoint.text = endpoints[value]!;
                                  secret.clear();
                                  model.clear();
                                  result = null;
                                });
                              }),
                    TextField(
                        controller: endpoint,
                        enabled: !checking,
                        keyboardType: TextInputType.url,
                        autocorrect: false,
                        onChanged: (s) {
                          secret.clear();
                          _reset(s);
                        },
                        decoration: const InputDecoration(
                            labelText: 'Full server endpoint')),
                    Padding(
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        child: Text(provider == 'Anthropic'
                            ? 'Messages format · x-api-key'
                            : 'Chat Completions format · Bearer token')),
                    if ([
                      'LM Studio',
                      'Ollama',
                      'llama.cpp',
                      'vLLM',
                      'Custom endpoint'
                    ].contains(provider))
                      const Text(
                          'Loopback connects to this device. For a PC serving a Galaxy device, use its trusted HTTPS endpoint.'),
                    TextField(
                        controller: model,
                        enabled: !checking,
                        onChanged: _reset,
                        autocorrect: false,
                        decoration: const InputDecoration(
                            labelText: 'Model identifier')),
                    TextField(
                        controller: secret,
                        enabled: !checking,
                        onChanged: _reset,
                        obscureText: true,
                        autocorrect: false,
                        enableSuggestions: false,
                        decoration: const InputDecoration(
                            labelText: 'API key (session only)')),
                    const SizedBox(height: 16),
                    const Text(
                        'Verify the destination before entering a key. Testing sends a small request to this model and may incur a charge. No game data is included.'),
                    if (result != null)
                      Padding(
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          child: Semantics(
                              liveRegion: true, child: Text(result!))),
                    OutlinedButton(
                        onPressed: checking ? null : _probe,
                        child: Text(checking ? 'Testing…' : 'Test connection')),
                    FilledButton(
                        onPressed: checking ? null : _use,
                        child: const Text('Use narrator')),
                  ])))));
}
