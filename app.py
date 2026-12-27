import os
from datetime import datetime
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
CORS(
    app,
    resources={r"/api/*": {"origins": "*"}},
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

database_url = os.environ.get("DATABASE_URL") or "sqlite:///secretaria.db"
if database_url.startswith("postgres://"):
  database_url = database_url.replace(
      "postgres://", "postgresql+psycopg://", 1
  )
elif database_url.startswith("postgresql://"):
  database_url = database_url.replace(
      "postgresql://", "postgresql+psycopg://", 1
  )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)



class Usuario(db.Model):
  id = db.Column(db.Integer, primary_key=True)
  nome = db.Column(db.String(150), nullable=False)
  email = db.Column(db.String(150), unique=True, nullable=False)
  senha_hash = db.Column(db.String(256), nullable=False)
  tipo = db.Column(db.String(20), default="aluno")


class Pedido(db.Model):
  id = db.Column(db.Integer, primary_key=True)
  nome_aluno = db.Column(db.String(150), nullable=False)
  dt_nascimento = db.Column(db.String(10), nullable=True)
  nome_mae = db.Column(db.String(150), nullable=True)
  nome_pai = db.Column(db.String(150), nullable=True)
  nr_tel_celular = db.Column(db.String(15), nullable=True)
  conclusao = db.Column(db.String(15), nullable=False)
  date_added = db.Column(db.DateTime, default=datetime.utcnow)
  descricao = db.Column(db.String(240), nullable=False)
  owner = db.Column(db.String(100), nullable=False)
  status = db.Column(db.String(20), default="pendente")

  def to_dict(self):
    return {
        "id": self.id,
        "nome_aluno": self.nome_aluno,
        "dt_nascimento": self.dt_nascimento,
        "nome_mae": self.nome_mae,
        "nome_pai": self.nome_pai,
        "nr_tel_celular": self.nr_tel_celular,
        "conclusao": self.conclusao,
        "date_added": self.date_added.strftime("%Y-%m-%d %H:%M:%S"),
        "descricao": self.descricao,
        "owner": self.owner,
        "status": self.status,
    }


@app.route("/")
def home():
  return jsonify({"message": "API SystDoc - Online"})


# --- ROTAS DE AUTENTICAÇÃO ---
@app.route("/api/cadastro", methods=["POST"])
def cadastrar():
  dados = request.json
  if Usuario.query.filter_by(email=dados.get("email")).first():
    return jsonify({"erro": "E-mail já cadastrado"}), 400

  novo_usuario = Usuario(
      nome=dados.get("nome"),
      email=dados.get("email"),
      senha_hash=generate_password_hash(dados.get("senha")),
      tipo="aluno",
  )
  db.session.add(novo_usuario)
  db.session.commit()
  return jsonify({"mensagem": "Aluno cadastrado com sucesso!"}), 201


@app.route("/api/login", methods=["POST"])
def login():
  dados = request.json
  usuario = Usuario.query.filter_by(email=dados.get("email")).first()

  if usuario and check_password_hash(usuario.senha_hash, dados.get("senha")):
    return (
        jsonify({
            "mensagem": "Login realizado",
            "usuario": {
                "id": usuario.id,
                "nome": usuario.nome,
                "email": usuario.email,
                "tipo": usuario.tipo,
            },
        }),
        200,
    )

  return jsonify({"erro": "Credenciais inválidas"}), 401


# --- ROTAS DE PEDIDOS ---
@app.route("/api/pedidos", methods=["GET", "POST"])
def gerenciar_pedidos():
  if request.method == "GET":
    owner = request.args.get("owner")
    if owner:
      pedidos = Pedido.query.filter_by(owner=owner).all()
    else:
      pedidos = Pedido.query.all()
    return jsonify([p.to_dict() for p in pedidos])

  if request.method == "POST":
    dados = request.json
    novo_pedido = Pedido(
        nome_aluno=dados.get("nome_aluno"),
        dt_nascimento=dados.get("dt_nascimento"),
        nome_mae=dados.get("nome_mae"),
        nome_pai=dados.get("nome_pai"),
        nr_tel_celular=dados.get("nr_tel_celular"),
        conclusao=dados.get("conclusao"),
        descricao=dados.get("descricao"),
        owner=dados.get("owner"),
        status="pendente",
    )
    db.session.add(novo_pedido)
    db.session.commit()
    return jsonify(novo_pedido.to_dict()), 201


@app.route("/api/pedidos/<int:id>/status", methods=["PATCH"])
def atualizar_status(id):
  pedido = Pedido.query.get_or_404(id)
  dados = request.json
  pedido.status = dados.get("status", pedido.status)
  db.session.commit()
  return jsonify(pedido.to_dict())


@app.route("/api/pedidos/<int:id>", methods=["GET", "PUT", "DELETE"])
def manipular_pedido_id(id):
  pedido = Pedido.query.get_or_404(id)

  if request.method == "GET":
    return jsonify(pedido.to_dict())

  if request.method == "PUT":
    dados = request.json
    pedido.nome_aluno = dados.get("nome_aluno", pedido.nome_aluno)
    pedido.dt_nascimento = dados.get("dt_nascimento", pedido.dt_nascimento)
    pedido.nome_mae = dados.get("nome_mae", pedido.nome_mae)
    pedido.nome_pai = dados.get("nome_pai", pedido.nome_pai)
    pedido.nr_tel_celular = dados.get("nr_tel_celular", pedido.nr_tel_celular)
    pedido.conclusao = dados.get("conclusao", pedido.conclusao)
    pedido.descricao = dados.get("descricao", pedido.descricao)
    pedido.status = dados.get("status", pedido.status)
    db.session.commit()
    return jsonify(pedido.to_dict())

  if request.method == "DELETE":
    db.session.delete(pedido)
    db.session.commit()
    return jsonify({"mensagem": "Pedido excluído com sucesso!"}), 200


with app.app_context():
  db.create_all()

  EMAIL_SECRETARIA = "secretaria@escola.com"
  SENHA_SECRETARIA = "admin123"

  admin = Usuario.query.filter_by(email=EMAIL_SECRETARIA).first()
  if not admin:
    novo_admin = Usuario(
        nome="Secretaria Escolar",
        email=EMAIL_SECRETARIA,
        senha_hash=generate_password_hash(SENHA_SECRETARIA),
        tipo="secretaria",
    )
    db.session.add(novo_admin)
    db.session.commit()

if __name__ == "__main__":
  app.run(debug=True, port=5000)

