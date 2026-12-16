"""Normalize Gemini text blocks, including v0.1 serialized content, without DB mutations."""
import ast
from markdown_it import MarkdownIt
md = MarkdownIt('commonmark', {'html': False, 'linkify': False})
def diagnosis_text(value):
    if isinstance(value,str):
        value=value[:200000]
        if value.lstrip().startswith(('[{','[{"','[')):
            try:
                parsed=ast.literal_eval(value)
                if isinstance(parsed,(list,dict)):return diagnosis_text(parsed)
            except (ValueError,SyntaxError,MemoryError,RecursionError):pass
        return value.strip()
    if isinstance(value,list):
        return '\n\n'.join(diagnosis_text(x) for x in value if isinstance(x,str) or isinstance(x,dict) and x.get('type')=='text').strip()
    if isinstance(value,dict) and value.get('type')=='text':return str(value.get('text','')).strip()
    return ''
def presentation(state):
    text=diagnosis_text(state.get('diagnosis',''))
    results=state.get('results') or []
    return {'diagnosis':text,'diagnosis_html':md.render(text),'counts':{
        'recovered':sum(x.get('result')=='recovered' for x in results),
        'escalated':sum(x.get('result')=='escalated' for x in results),
        'already_resolved':sum(x.get('result')=='already_resolved' for x in results)}}
