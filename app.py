from flask import Flask, request, jsonify
from flask_cors import CORS
from openai import OpenAI
from dotenv import load_dotenv
import json
import os

# Carrega variáveis do .env
load_dotenv(override=True)

app = Flask(__name__)
CORS(app)

# Cliente OpenAI
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

@app.route("/chat", methods=["POST"])
def chat():

    data = request.json

    mensagem_usuario = data.get("message")
    idioma = data.get("language", "Espanhol")
    objetivo = data.get("objective", "Melhorar a conversação")
    historico = data.get("history", [])
    resumo_selecionado = data.get("selectedSummary")
    contexto_salvo = ""

    if isinstance(resumo_selecionado, dict):
        contexto_salvo = resumo_selecionado.get("summary", "")
    elif resumo_selecionado:
        contexto_salvo = str(resumo_selecionado)

    developer_prompt = (
        f"Você é o ChatLingo AI, um tutor de idiomas. "
        f"O idioma de prática é {idioma}. "
        f"O objetivo do aluno é: {objetivo}. "
        "Responda de forma útil, natural e didática, mantendo o foco no aprendizado."
    )

    if contexto_salvo:
        developer_prompt += (
            f" Contexto recuperado de uma conversa anterior: {contexto_salvo}"
        )

    mensagens = [
        {
            "role": "developer",
            "content": developer_prompt
        },
        *historico,
        {
            "role": "user",
            "content": mensagem_usuario
        }
    ]

    try:

        resposta = client.responses.create(
            model="gpt-4o-mini",
            input=mensagens,
            text={
                "format": {
                    "type": "text"
                },

            "verbosity": "medium"
            },

            store=True,
        )

        texto = resposta.output_text

        return jsonify({
            "reply": texto
        })

    except Exception as e:

        print("ERRO OPENAI:")
        print(e)

        return jsonify({
            "error": str(e)
        }), 500

@app.route("/summarize", methods=["POST"])
def summarize():

    data = request.json

    idioma = data.get("language", "Espanhol")
    objetivo = data.get("objective", "Melhorar a conversação")
    historico = data.get("history", [])

    if not historico:
        return jsonify({
            "title": "Conversa salva",
            "summary": ""
        })

    conversa = "\n".join(
        f"{mensagem.get('role', 'user')}: {mensagem.get('content', '')}"
        for mensagem in historico
    )

    try:

        resposta = client.responses.create(
            model="gpt-4o-mini",
            input=[
                {
                    "role": "developer",
                    "content": (
                        "Você resume conversas de estudo de idiomas para memória futura. "
                        "Retorne somente JSON válido com as chaves title e summary."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Idioma: {idioma}\n"
                        f"Objetivo: {objetivo}\n"
                        f"Conversa:\n{conversa}\n\n"
                        "Crie um título curto e um resumo compacto com pontos importantes, "
                        "dúvidas, correções e vocabulário praticado."
                    )
                }
            ],
            text={
                "format": {
                    "type": "text"
                },

            "verbosity": "low"
            },
            store=True,
        )

        texto = resposta.output_text.strip()
        texto = texto.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        resumo = json.loads(texto)

        return jsonify({
            "title": resumo.get("title", "Conversa salva"),
            "summary": resumo.get("summary", "")
        })

    except Exception as e:

        print("ERRO AO RESUMIR:")
        print(e)

        return jsonify({
            "error": str(e)
        }), 500

@app.route("/healthy", methods=["GET"])
def healthy():
    return jsonify({
            "status_code": 200
        })

if __name__ == "__main__":
    app.run(debug=True)
