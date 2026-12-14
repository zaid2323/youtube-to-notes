import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

root = Path(__file__).resolve().parent.parent
workflow = json.loads((root / 'youtube_n8n_workflow.json').read_text(encoding='utf-8'))
drop = {'n8n-nodes-base.form', 'n8n-nodes-base.convertToFile'}
nodes = [n for n in workflow['nodes'] if n['type'] not in drop]
names = {n['name'] for n in nodes}
connections = {name: groups for name, groups in workflow['connections'].items() if name in names}
trigger = nodes[0]
trigger.update(type='n8n-nodes-base.webhook', typeVersion=2,
               parameters=dict(httpMethod='POST', path='youtube-to-notes-app', responseMode='lastNode', options={}))
for node in nodes:
    for key in ('id', 'webhookId'):
        if key in node:
            node[key] = str(uuid5(NAMESPACE_URL, 'youtube-to-notes-app/' + node[key]))
    if node['name'] == 'Code (Extract ID & Transcript)':
        node['parameters']['jsCode'] = node['parameters']['jsCode'].replace('$input.first().json.youtube_url', '$input.first().json.body?.youtube_url')
    if node['name'] == 'Stop and Error':
        node.update(type='n8n-nodes-base.code', typeVersion=2, parameters={
            'jsCode': """const { error } = $input.first().json;
return [{ json: { error: typeof error === 'string' && error ? error : 'Sous-titres absents, inaccessibles ou trop courts.' } }];"""})
connections.pop('Validate Markdown', None)
workflow.update(id='YtNotesWeb2026D1', name='YouTube-to-Notes · Application web', nodes=nodes, connections=connections)
(root / 'youtube_n8n_web_workflow.json').write_text(json.dumps(workflow, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
