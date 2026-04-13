import telebot
from telebot import types
import sqlite3
import mercadopago
import threading
import time
from datetime import datetime

TOKEN = "8772318124:AAHET7O_a6go72I4bjy3zX_5FRAfBvEhb7M"
ADMIN_ID = 7507780755
MP_TOKEN = "APP_USR-2397649990731823-022808-d6e93ed0cee737ffb1d999411527fdb2-3130145391"
VALOR_MINIMO = 5  # Pagamento mínimo

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")
sdk = mercadopago.SDK(MP_TOKEN)

db = sqlite3.connect("bot.db", check_same_thread=False)
cursor = db.cursor()

# ==================== DATABASE ====================

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
id INTEGER PRIMARY KEY,
username TEXT,
saldo REAL DEFAULT 0,
gasto REAL DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS historico(
id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INTEGER,
produto TEXT,
valor REAL,
data TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS valores_recarga(
id INTEGER PRIMARY KEY AUTOINCREMENT,
operadora TEXT,
valor_recarga REAL,
valor_pagar REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS streaming(
id INTEGER PRIMARY KEY AUTOINCREMENT,
nome TEXT,
valor REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS pagamentos(
id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INTEGER,
payment_id TEXT,
valor REAL,
status TEXT
)
""")

db.commit()

# ==================== MENU PRINCIPAL ====================

def menu():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📱 Fazer Recarga", callback_data="fazer_recarga"))
    markup.add(types.InlineKeyboardButton("📺 Streaming", callback_data="streaming"))
    markup.add(types.InlineKeyboardButton("💰 Meu Saldo", callback_data="saldo"), types.InlineKeyboardButton("📋 Histórico", callback_data="historico"))
    markup.add(types.InlineKeyboardButton("👤 Perfil", callback_data="status"))
    return markup

def voltar():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="menu"))
    return markup

def receber_numero(message):
    numero = message.text
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("📡 CLARO", callback_data=f"op|CLARO|{numero}"),
        types.InlineKeyboardButton("📡 TIM", callback_data=f"op|TIM|{numero}")
    )
    bot.send_message(
        message.chat.id,
        "📱 Por favor, selecione a operadora desejada para continuar com sua recarga:",
        reply_markup=markup
    )

# ==================== FUNÇÃO PARA ENVIAR MENSAGEM COM BOTÃO ====================

def enviar_mensagem_com_botao(user_id, numero_telefone=None, valor=None, operadora=None):
    """
    Envia uma mensagem personalizada com botão de confirmação para um usuário específico
    O botão apenas confirma o recebimento, sem enviar comprovante automático
    """
    
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    btn_confirmar = types.InlineKeyboardButton(
        text="✅ CONFIRMAR RECEBIMENTO", 
        callback_data=f"confirmar_recarga_{user_id}"
    )
    
    markup.add(btn_confirmar)
    
    mensagem = f"""
✅ <b>RECARGA CONCLUÍDA COM SUCESSO!</b> ✅

Prezado(a) cliente, informamos que sua solicitação de recarga foi processada e concluída com êxito através da <b>Recarga Fly</b>.

📱 <b>Número destinatário:</b> {numero_telefone if numero_telefone else 'Não informado'}
💰 <b>Valor da recarga:</b> R$ {valor if valor else '--'}
📡 <b>Operadora:</b> {operadora if operadora else 'CLARO / TIM'}

<b>Status atual:</b> CONCLUÍDO ✓
<b>Protocolo interno:</b> #{hash(str(user_id)) % 1000000}

Os créditos solicitados já se encontram disponíveis em sua linha telefônica. 
Caso não identifique o valor em seu saldo em até alguns minutos, orientamos que aguarde um breve período ou entre em contato com nossa central de atendimento.

👉 <b>Clique no botão abaixo para confirmar que recebeu esta notificação</b>
"""
    
    bot.send_message(
        user_id, 
        mensagem, 
        parse_mode='HTML', 
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data.startswith("confirmar_recarga_"))
def handle_confirmacao(call):
    user_id = int(call.data.split("_")[2])
    
    if call.from_user.id != user_id:
        bot.answer_callback_query(call.id, "⚠️ Atenção: Esta notificação pertence a outro usuário.", show_alert=True)
        return
    
    bot.edit_message_text(
        f"✅ <b>Confirmação registrada com sucesso!</b>\n\nPrezado(a) cliente, agradecemos pela sua confirmação.\n\nA equipe <b>Recarga Fly</b> permanece à sua disposição para qualquer eventualidade.\n\nTenha um excelente dia!",
        call.message.chat.id,
        call.message.message_id,
        parse_mode='HTML'
    )
    
    bot.answer_callback_query(call.id, "✅ Confirmação registrada! Obrigado.", show_alert=False)

# ==================== START ====================

@bot.message_handler(commands=['start'])
def start(msg):
    cursor.execute(
        "INSERT OR IGNORE INTO users(id,username) VALUES(?,?)",
        (msg.from_user.id, msg.from_user.username)
    )
    db.commit()
    
    boas_vindas = f"""
✨ <b>Bem-vindo(a) à Recarga Fly, {msg.from_user.first_name or msg.from_user.username or 'cliente'}!</b> ✨

Somos uma plataforma especializada em recargas de celular e produtos de streaming, oferecendo segurança, agilidade e os melhores preços do mercado.

📱 <b>Nossos serviços disponíveis:</b>
• Recargas para operadoras CLARO e TIM
• Planos e assinaturas de streaming
• Atendimento rápido e suporte dedicado

Utilize o menu abaixo para navegar por nossas opções e realizar suas aquisições com total tranquilidade.

<b>É um prazer tê-lo(a) conosco!</b>
"""
    
    bot.send_message(
        msg.chat.id,
        boas_vindas,
        reply_markup=menu()
    )

# ==================== MENU ====================

@bot.callback_query_handler(func=lambda c: c.data == "menu")
def voltar_menu(call):
    bot.edit_message_text(
        "🏠 <b>Menu Principal - Recarga Fly</b>\n\nPor favor, selecione uma das opções abaixo para continuar utilizando nossos serviços:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=menu()
    )

# ==================== ESCOLHER OPERADORA ====================

@bot.callback_query_handler(func=lambda call: call.data.startswith("op|"))
def escolher_operadora(call):
    data = call.data.split("|")
    operadora = data[1]
    numero = data[2]
    
    markup = types.InlineKeyboardMarkup()
    
    cursor.execute(
        "SELECT valor_recarga,valor_pagar FROM valores_recarga WHERE operadora=?",
        (operadora,)
    )
    valores = cursor.fetchall()
    
    if not valores:
        bot.answer_callback_query(call.id, "❌ No momento não há valores de recarga cadastrados para esta operadora. Por favor, tente novamente mais tarde.", show_alert=True)
        return
    
    for v in valores:
        markup.add(
            types.InlineKeyboardButton(
                f"💰 R$ {v[0]:.2f}",
                callback_data=f"comprar|{numero}|{operadora}|{v[0]}|{v[1]}"
            )
        )
    
    markup.add(types.InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="menu"))
    
    bot.edit_message_text(
        f"📞 <b>Operadora selecionada:</b> {operadora}\n☎️ <b>Número destinatário:</b> {numero}\n\n⚜️ <b>Selecione o valor da recarga desejada:</b>\n\nOs valores abaixo já incluem nossa tarifa de serviço e garantem processamento imediato.",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )
    
# ==================== COMPRAR RECARGA ====================

@bot.callback_query_handler(func=lambda call: call.data.startswith("comprar|"))
def comprar_recarga(call):
    data = call.data.split("|")
    numero = data[1]
    operadora = data[2]
    valor_recarga = float(data[3])
    valor_pago = float(data[4])
    
    cursor.execute("SELECT saldo FROM users WHERE id=?", (call.from_user.id,))
    saldo = cursor.fetchone()[0]
    
    if saldo < valor_pago:
        faltante = valor_pago - saldo
        bot.answer_callback_query(
            call.id, 
            f"❌ Saldo insuficiente para realizar esta operação.\n\nValor necessário: R$ {valor_pago:.2f}\nSeu saldo atual: R$ {saldo:.2f}\nFaltam: R$ {faltante:.2f}\n\nPor favor, adicione saldo em sua conta para continuar.", 
            show_alert=True
        )
        return
    
    cursor.execute(
        "UPDATE users SET saldo=saldo-?, gasto=gasto+? WHERE id=?",
        (valor_pago, valor_pago, call.from_user.id)
    )
    
    cursor.execute(
        "INSERT INTO historico(user_id,produto,valor,data) VALUES(?,?,?,?)",
        (call.from_user.id, f"Recarga {operadora} - {numero}", valor_recarga, str(datetime.now()))
    )
    
    db.commit()
    
    bot.send_message(
        call.message.chat.id,
        f"✅ <b>Recarga solicitada com sucesso!</b>\n\n"
        f"📱 <b>Número destinatário:</b> {numero}\n"
        f"📡 <b>Operadora:</b> {operadora}\n"
        f"💰 <b>Valor da recarga:</b> R$ {valor_recarga:.2f}\n"
        f"💳 <b>Valor debitado da carteira:</b> R$ {valor_pago:.2f}\n\n"
        f"⏳ <b>Prazo de processamento:</b> Sua solicitação será processada em até 3 horas.\n"
        f"📧 Você receberá uma notificação assim que sua recarga for concluída.\n\n"
        f"Agradecemos pela preferência!",
        parse_mode='HTML'
    )
    
    bot.send_message(
        ADMIN_ID,
        f"📱 <b>NOVA SOLICITAÇÃO DE RECARGA - Recarga Fly</b>\n—————————————\n\n"
        f"👤 <b>Cliente:</b> @{call.from_user.username or 'sem_username'}\n"
        f"🆔 <b>ID do cliente:</b> {call.from_user.id}\n"
        f"☎️ <b>Número destinatário:</b> {numero}\n"
        f"📞 <b>Operadora:</b> {operadora}\n"
        f"💰 <b>Valor da recarga:</b> R$ {valor_recarga:.2f}\n"
        f"💳 <b>Valor pago pelo cliente:</b> R$ {valor_pago:.2f}\n"
        f"⏰ <b>Data e hora:</b> {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}\n—————————————\n"
        f"⚠️ Favor processar esta solicitação em breve.",
        parse_mode='HTML'
    )

# ==================== PERFIL DO USUÁRIO ====================

@bot.callback_query_handler(func=lambda c: c.data == "status")
def status(call):
    cursor.execute("SELECT gasto FROM users WHERE id=?", (call.from_user.id,))
    gasto = cursor.fetchone()[0]
    
    txt = f"""
👤 <b>Informações da sua conta - Recarga Fly</b>
———————————————

🆔 <b>Seu identificador:</b> <code>{call.from_user.id}</code>
📊 <b>Total investido em nossos serviços:</b> R$ {gasto:.2f}
⭐ <b>Tipo de conta:</b> Cliente Premium

———————————————
Agradecemos por fazer parte da nossa comunidade!
"""
    
    bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, reply_markup=voltar())

# ==================== HISTÓRICO ====================

@bot.callback_query_handler(func=lambda c: c.data == "historico")
def historico(call):
    cursor.execute(
        "SELECT produto,valor,data FROM historico WHERE user_id=? ORDER BY id DESC LIMIT 20",
        (call.from_user.id,)
    )
    dados = cursor.fetchall()
    
    if not dados:
        txt = "📋 <b>Histórico de transações</b>\n\nVocê ainda não realizou nenhuma transação em nossa plataforma.\n\n💡 Faça sua primeira recarga ou adquira um produto de streaming para começar a utilizar nossos serviços!"
    else:
        txt = "📋 <b>Histórico de transações - Recarga Fly</b>\n\n<i>Abaixo estão listadas suas últimas transações realizadas em nossa plataforma:</i>\n\n"
        for p in dados:
            txt += f"• {p[0]} - <b>R$ {p[1]:.2f}</b> - {p[2][:19]}\n"
    
    bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, reply_markup=voltar())

# ==================== SALDO ====================

@bot.callback_query_handler(func=lambda c: c.data == "saldo")
def saldo(call):
    cursor.execute("SELECT saldo FROM users WHERE id=?", (call.from_user.id,))
    saldo = cursor.fetchone()[0]
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("➕ Adicionar Saldo via PIX", callback_data="addsaldo"))
    markup.add(types.InlineKeyboardButton("⬅️ Voltar ao Menu Principal", callback_data="menu"))
    
    bot.edit_message_text(
        f"💰 <b>Saldo disponível em sua carteira Recarga Fly</b>\n\n<b>Valor atual:</b> R$ {saldo:.2f}\n\nCom este saldo você pode adquirir recargas de celular, assinaturas de streaming e outros produtos disponíveis em nossa plataforma.\n\nClique no botão abaixo para adicionar fundos à sua conta:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

# ==================== FAZER RECARGA ====================

@bot.callback_query_handler(func=lambda call: call.data == "fazer_recarga")
def fazer_recarga(call):
    msg = bot.send_message(
        call.message.chat.id,
        "📱 <b>Solicitação de Recarga</b>\n\nPor favor, informe o número de telefone que deseja recarregar, incluindo o DDD (apenas dígitos).\n\n<b>Exemplo:</b> 11999998888\n\n⚠️ Verifique se o número está correto antes de prosseguir, pois não nos responsabilizamos por envios para números incorretos.",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, receber_numero)

# ==================== STREAMING ====================

@bot.callback_query_handler(func=lambda c: c.data == "streaming")
def listar_streaming(call):
    cursor.execute("SELECT * FROM streaming")
    dados = cursor.fetchall()
    
    markup = types.InlineKeyboardMarkup()
    
    if not dados:
        markup.add(types.InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="menu"))
        bot.edit_message_text(
            "📺 <b>Produtos de Streaming</b>\n\nNo momento não há produtos de streaming disponíveis em nossa plataforma.\n\nPor favor, aguarde novos lançamentos ou retorne em breve para conferir nossas novidades.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )
        return
    
    for p in dados:
        markup.add(types.InlineKeyboardButton(
            f"📺 {p[1]} - R$ {p[2]:.2f}",
            callback_data=f"buystream_{p[0]}"
        ))
    
    markup.add(types.InlineKeyboardButton("⬅️ Voltar ao Menu", callback_data="menu"))
    
    bot.edit_message_text(
        "📺 <b>Produtos de Streaming Disponíveis</b>\n\nSelecione um dos produtos abaixo para adquirir sua assinatura:\n\n✅ Pagamento via saldo da carteira\n✅ Entrega imediata após confirmação\n✅ Suporte garantido",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

# ==================== COMPRAR STREAMING ====================

@bot.callback_query_handler(func=lambda c: c.data.startswith("buystream_"))
def comprar_stream(call):
    pid = call.data.split("_")[1]
    
    cursor.execute("SELECT nome,valor FROM streaming WHERE id=?", (pid,))
    produto = cursor.fetchone()
    
    cursor.execute("SELECT saldo FROM users WHERE id=?", (call.from_user.id,))
    saldo = cursor.fetchone()[0]
    
    if saldo < produto[1]:
        faltante = produto[1] - saldo
        bot.answer_callback_query(
            call.id,
            f"❌ Saldo insuficiente para adquirir este produto.\n\nValor necessário: R$ {produto[1]:.2f}\nSeu saldo atual: R$ {saldo:.2f}\nFaltam: R$ {faltante:.2f}\n\nAdicione saldo em sua conta e tente novamente.",
            show_alert=True
        )
        return
    
    cursor.execute(
        "UPDATE users SET saldo=saldo-?, gasto=gasto+? WHERE id=?",
        (produto[1], produto[1], call.from_user.id)
    )
    
    cursor.execute(
        "INSERT INTO historico(user_id,produto,valor,data) VALUES(?,?,?,?)",
        (call.from_user.id, f"Streaming - {produto[0]}", produto[1], str(datetime.now()))
    )
    
    db.commit()
    
    bot.send_message(
        call.from_user.id,
        f"✅ <b>Compra realizada com sucesso!</b>\n\n📺 <b>Produto adquirido:</b> {produto[0]}\n💰 <b>Valor pago:</b> R$ {produto[1]:.2f}\n\n⏳ <b>Status:</b> Aguardando processamento\n📧 Você receberá os dados de acesso em breve em sua conversa.\n\nAgradecemos pela preferência!",
        parse_mode='HTML'
    )
    
    bot.send_message(
        ADMIN_ID,
        f"📺 <b>NOVA COMPRA - PRODUTO STREAMING</b>\n—————————————\n\n"
        f"👤 <b>Cliente:</b> @{call.from_user.username or 'sem_username'}\n"
        f"🆔 <b>ID do cliente:</b> {call.from_user.id}\n"
        f"📺 <b>Produto:</b> {produto[0]}\n"
        f"💰 <b>Valor pago:</b> R$ {produto[1]:.2f}\n"
        f"⏰ <b>Data e hora:</b> {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}\n—————————————\n"
        f"⚠️ Favor enviar os dados de acesso para o cliente o mais breve possível.",
        parse_mode='HTML'
    )

# ==================== PIX ====================

@bot.callback_query_handler(func=lambda c: c.data == "addsaldo")
def add_saldo(call):
    msg = bot.send_message(
        call.from_user.id, 
        f"💰 <b>Adição de Saldo - Recarga Fly</b>\n\nPor favor, digite o valor que deseja adicionar à sua carteira.\n\n♦️ <b>Valor mínimo permitido:</b> R$ {VALOR_MINIMO:.2f}\n\n⚠️ Após a confirmação do pagamento, o valor será creditado automaticamente em sua conta.",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, gerar_pix)

def gerar_pix(msg):
    try:
        valor = float(msg.text)
    except ValueError:
        bot.send_message(msg.chat.id, "❌ Valor inválido. Por favor, digite apenas números (exemplo: 10 ou 25.50).")
        return
    
    if valor < VALOR_MINIMO:
        bot.send_message(
            msg.chat.id, 
            f"❌ <b>Valor abaixo do mínimo permitido</b>\n\nO valor mínimo para depósito via PIX é de <b>R$ {VALOR_MINIMO:.2f}</b>.\n\nPor favor, informe um valor igual ou superior a este para prosseguir com sua recarga de saldo.",
            parse_mode='HTML'
        )
        return
    
    payment_data = {
        "transaction_amount": valor,
        "payment_method_id": "pix",
        "payer": {"email": "cliente@recargafly.com"}
    }
    
    payment = sdk.payment().create(payment_data)
    
    payment_id = payment["response"]["id"]
    pix = payment["response"]["point_of_interaction"]["transaction_data"]["qr_code"]
    
    cursor.execute(
        "INSERT INTO pagamentos(user_id,payment_id,valor,status) VALUES(?,?,?,?)",
        (msg.from_user.id, payment_id, valor, "pendente")
    )
    db.commit()
    
    bot.send_message(
        msg.chat.id, 
        f"💰 <b>SOLICITAÇÃO DE DEPÓSITO - Recarga Fly</b> 💰\n\n"
        f"<b>Valor solicitado:</b> R$ {valor:.2f}\n\n"
        f"⚡ <b>Confirmação automática:</b>\n"
        f"Assim que o pagamento for identificado pelo nosso sistema, o valor será creditado automaticamente em seu saldo.\n\n"
        f"⚠️ <b>Instruções importantes:</b>\n"
        f"• Envie EXATAMENTE o valor de R$ {valor:.2f}\n"
        f"• O código PIX é válido por aproximadamente 30 minutos\n"
        f"• Pagamentos podem levar até 2 minutos para serem confirmados\n"
        f"• Em caso de problemas, entre em contato com nosso suporte\n\n"
        f"📋 <b>Copie e cole o código abaixo no seu aplicativo bancário:</b>\n\n"
        f"<code>{pix}</code>"
    )

# ==================== VERIFICAR PIX ====================

def verificar_pix():
    while True:
        cursor.execute(
            "SELECT id,user_id,payment_id,valor FROM pagamentos WHERE status='pendente'"
        )
        dados = cursor.fetchall()
        
        for p in dados:
            payment = sdk.payment().get(p[2])
            status = payment["response"]["status"]
            
            if status == "approved":
                cursor.execute("UPDATE pagamentos SET status='pago' WHERE id=?", (p[0],))
                cursor.execute("UPDATE users SET saldo=saldo+? WHERE id=?", (p[3], p[1]))
                db.commit()
                
                bot.send_message(
                    p[1], 
                    f"✅ <b>Pagamento confirmado com sucesso!</b>\n\n"
                    f"💰 <b>Valor creditado em sua carteira:</b> R$ {p[3]:.2f}\n\n"
                    f"Você já pode utilizar seu saldo para adquirir recargas e produtos de streaming em nossa plataforma.\n\n"
                    f"Agradecemos pela confiança e preferência!",
                    parse_mode='HTML'
                )
        
        time.sleep(20)

threading.Thread(target=verificar_pix, daemon=True).start()

# ==================== PAINEL ADMINISTRATIVO ====================

@bot.message_handler(commands=['admin'])
def admin(msg):
    if msg.from_user.id != ADMIN_ID:
        return
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("➕ Criar Produto Streaming", callback_data="admin_stream"),
        types.InlineKeyboardButton("➕ Configurar Valor Recarga", callback_data="admin_recarga")
    )
    markup.add(
        types.InlineKeyboardButton("💰 Adicionar Saldo a Usuário", callback_data="admin_saldo"),
        types.InlineKeyboardButton("📢 Broadcast para Todos", callback_data="admin_bc")
    )
    markup.add(
        types.InlineKeyboardButton("📩 Enviar Mensagem Individual", callback_data="admin_msg_user"),
        types.InlineKeyboardButton("✅ Enviar Comprovante com Botão", callback_data="admin_comprovante")
    )
    
    bot.send_message(
        msg.chat.id, 
        "🫅 <b>PAINEL ADMINISTRATIVO - Recarga Fly</b>\n\nSelecione uma das opções abaixo para gerenciar sua plataforma:",
        parse_mode='HTML',
        reply_markup=markup
    )

# ==================== CRIAR STREAMING ====================

@bot.callback_query_handler(func=lambda c: c.data == "admin_stream")
def admin_stream(call):
    msg = bot.send_message(
        call.from_user.id, 
        "📺 <b>Cadastro de Produto Streaming</b>\n\nEnvie os dados no seguinte formato:\n\n<code>NOME VALOR</code>\n\n<b>Exemplo:</b>\n<code>Netflix 20</code>\n\nO valor deve ser informado em Reais (R$).",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, salvar_stream)

def salvar_stream(msg):
    try:
        partes = msg.text.split()
        nome = ' '.join(partes[:-1])
        valor = float(partes[-1])
        
        cursor.execute(
            "INSERT INTO streaming(nome,valor) VALUES(?,?)",
            (nome, valor)
        )
        db.commit()
        
        bot.send_message(
            msg.chat.id, 
            f"✅ <b>Produto cadastrado com sucesso!</b>\n\n📺 <b>Nome:</b> {nome}\n💰 <b>Valor:</b> R$ {valor:.2f}",
            parse_mode='HTML'
        )
    except:
        bot.send_message(msg.chat.id, "❌ <b>Formato inválido!</b>\n\nUtilize: NOME VALOR\nExemplo: Netflix 20", parse_mode='HTML')

# ==================== CRIAR RECARGA ====================

@bot.callback_query_handler(func=lambda c: c.data == "admin_recarga")
def admin_recarga(call):
    msg = bot.send_message(
        call.from_user.id, 
        "📱 <b>Cadastro de Valor de Recarga</b>\n\nEnvie os dados no seguinte formato:\n\n<code>OPERADORA VALOR_RECARGA VALOR_PAGAR</code>\n\n<b>Exemplo:</b>\n<code>CLARO 20 18</code>\n\n• OPERADORA: CLARO ou TIM\n• VALOR_RECARGA: Valor que o cliente recebe\n• VALOR_PAGAR: Valor descontado do saldo do cliente",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, salvar_recarga)

def salvar_recarga(msg):
    try:
        operadora, valor_recarga, valor_pagar = msg.text.split()
        
        cursor.execute(
            "INSERT INTO valores_recarga(operadora,valor_recarga,valor_pagar) VALUES(?,?,?)",
            (operadora.upper(), float(valor_recarga), float(valor_pagar))
        )
        db.commit()
        
        bot.send_message(
            msg.chat.id, 
            f"✅ <b>Valor de recarga configurado com sucesso!</b>\n\n📡 <b>Operadora:</b> {operadora.upper()}\n💰 <b>Valor entregue ao cliente:</b> R$ {float(valor_recarga):.2f}\n💳 <b>Valor debitado do saldo:</b> R$ {float(valor_pagar):.2f}",
            parse_mode='HTML'
        )
    except:
        bot.send_message(msg.chat.id, "❌ <b>Formato inválido!</b>\n\nUtilize: OPERADORA VALOR_RECARGA VALOR_PAGAR\nExemplo: CLARO 20 18", parse_mode='HTML')

# ==================== ADICIONAR SALDO ====================

@bot.callback_query_handler(func=lambda c: c.data == "admin_saldo")
def admin_saldo(call):
    msg = bot.send_message(
        call.from_user.id, 
        "💰 <b>Adicionar Saldo a Usuário</b>\n\nEnvie os dados no seguinte formato:\n\n<code>ID_USUÁRIO VALOR</code>\n\n<b>Exemplo:</b>\n<code>123456789 50</code>\n\nPara descobrir o ID do usuário, peça para ele enviar qualquer mensagem ao bot ou utilize o comando /id (se configurado).",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, salvar_saldo)

def salvar_saldo(msg):
    try:
        uid, valor = msg.text.split()
        valor_float = float(valor)
        
        cursor.execute(
            "UPDATE users SET saldo=saldo+? WHERE id=?",
            (valor_float, int(uid))
        )
        db.commit()
        
        try:
            bot.send_message(
                int(uid), 
                f"💰 <b>Saldo adicionado à sua conta!</b>\n\nUm valor de <b>R$ {valor_float:.2f}</b> foi creditado em sua carteira Recarga Fly.\n\nAgora você pode utilizar este saldo para adquirir recargas e produtos de streaming em nossa plataforma.\n\nAgradecemos pela preferência!",
                parse_mode='HTML'
            )
        except:
            pass
        
        bot.send_message(
            msg.chat.id, 
            f"✅ <b>Saldo adicionado com sucesso!</b>\n\n👤 <b>Usuário ID:</b> {uid}\n💰 <b>Valor adicionado:</b> R$ {valor_float:.2f}",
            parse_mode='HTML'
        )
    except:
        bot.send_message(msg.chat.id, "❌ <b>Formato inválido!</b>\n\nUtilize: ID VALOR\nExemplo: 123456789 50", parse_mode='HTML')

# ==================== BROADCAST ====================

@bot.callback_query_handler(func=lambda c: c.data == "admin_bc")
def broadcast(call):
    markup = types.InlineKeyboardMarkup()
    bt1 = types.InlineKeyboardButton("📝 Apenas Texto", callback_data="bc_texto")
    bt2 = types.InlineKeyboardButton("🖼 Imagem com Legenda", callback_data="bc_foto")
    markup.add(bt1, bt2)
    
    bot.send_message(
        call.from_user.id, 
        "📢 <b>Broadcast - Envio em Massa</b>\n\nSelecione o tipo de mensagem que deseja enviar para todos os usuários da plataforma:\n\n⚠️ <b>Atenção:</b> Esta ação enviará mensagens para TODOS os usuários cadastrados.",
        parse_mode='HTML',
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data == "bc_texto")
def bc_texto(call):
    msg = bot.send_message(
        call.from_user.id, 
        "📝 <b>Broadcast de Texto</b>\n\nEnvie a mensagem que será enviada para todos os usuários:",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, enviar_bc_texto)

def enviar_bc_texto(msg):
    cursor.execute("SELECT id FROM users")
    users = cursor.fetchall()
    
    enviados = 0
    falhas = 0
    
    for u in users:
        try:
            bot.send_message(u[0], msg.text, parse_mode='HTML')
            enviados += 1
        except:
            falhas += 1
        time.sleep(0.05)
    
    bot.send_message(
        msg.chat.id, 
        f"✅ <b>Broadcast concluído!</b>\n\n📨 <b>Mensagens enviadas com sucesso:</b> {enviados}\n⚠️ <b>Falhas no envio:</b> {falhas}\n📊 <b>Total de usuários na base:</b> {len(users)}",
        parse_mode='HTML'
    )

@bot.callback_query_handler(func=lambda c: c.data == "bc_foto")
def bc_foto(call):
    msg = bot.send_message(
        call.from_user.id, 
        "🖼 <b>Broadcast com Imagem</b>\n\nEnvie a FOTO que será enviada para todos os usuários.\n\nVocê pode adicionar uma legenda na mensagem ao enviar a foto.",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, enviar_bc_foto)

def enviar_bc_foto(msg):
    if not msg.photo:
        bot.send_message(msg.chat.id, "❌ <b>Erro:</b> Envie uma foto com legenda.", parse_mode='HTML')
        return
    
    foto = msg.photo[-1].file_id
    legenda = msg.caption if msg.caption else ""
    
    cursor.execute("SELECT id FROM users")
    users = cursor.fetchall()
    
    enviados = 0
    falhas = 0
    
    for u in users:
        try:
            bot.send_photo(u[0], foto, caption=legenda, parse_mode='HTML')
            enviados += 1
        except:
            falhas += 1
        time.sleep(0.05)
    
    bot.send_message(
        msg.chat.id, 
        f"✅ <b>Broadcast com imagem concluído!</b>\n\n📨 <b>Mensagens enviadas com sucesso:</b> {enviados}\n⚠️ <b>Falhas no envio:</b> {falhas}\n📊 <b>Total de usuários na base:</b> {len(users)}",
        parse_mode='HTML'
    )

# ==================== ENVIAR MENSAGEM INDIVIDUAL ====================

@bot.callback_query_handler(func=lambda c: c.data == "admin_msg_user")
def msg_user(call):
    msg = bot.send_message(
        call.from_user.id, 
        "👤 <b>Envio de Mensagem Individual</b>\n\nDigite o ID do usuário que receberá a mensagem:\n\n💡 <b>Dica:</b> Para descobrir o ID, peça para o usuário enviar qualquer mensagem ao bot.",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, escolher_tipo_msg)

def escolher_tipo_msg(msg):
    user_id = msg.text.strip()
    
    try:
        user_id_int = int(user_id)
    except ValueError:
        bot.send_message(msg.chat.id, "❌ ID inválido. Digite apenas números.")
        return
    
    markup = types.InlineKeyboardMarkup()
    bt1 = types.InlineKeyboardButton("📝 Somente Texto", callback_data=f"user_texto_{user_id_int}")
    bt2 = types.InlineKeyboardButton("🖼 Imagem com Texto", callback_data=f"user_foto_{user_id_int}")
    markup.add(bt1, bt2)
    
    bot.send_message(
        msg.chat.id, 
        f"📩 <b>Envio para o usuário ID: {user_id_int}</b>\n\nEscolha o tipo de mensagem que deseja enviar:",
        parse_mode='HTML',
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data.startswith("user_texto_"))
def user_texto(call):
    user_id = call.data.split("_")[2]
    
    msg = bot.send_message(
        call.from_user.id, 
        f"📝 <b>Envio de Texto para o usuário {user_id}</b>\n\nDigite o texto da mensagem que será enviada:",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, enviar_texto_user, user_id)

def enviar_texto_user(msg, user_id):
    try:
        bot.send_message(int(user_id), msg.text, parse_mode='HTML')
        bot.send_message(
            msg.chat.id, 
            f"✅ <b>Mensagem enviada com sucesso para o usuário {user_id}!</b>",
            parse_mode='HTML'
        )
    except Exception as e:
        bot.send_message(
            msg.chat.id, 
            f"❌ <b>Não foi possível enviar a mensagem.</b>\n\nErro: {str(e)}\n\nVerifique se o ID está correto e se o usuário já interagiu com o bot.",
            parse_mode='HTML'
        )

@bot.callback_query_handler(func=lambda c: c.data.startswith("user_foto_"))
def user_foto(call):
    user_id = call.data.split("_")[2]
    
    msg = bot.send_message(
        call.from_user.id, 
        f"🖼 <b>Envio de Imagem para o usuário {user_id}</b>\n\nEnvie a foto (pode incluir legenda):",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, enviar_foto_user, user_id)

def enviar_foto_user(msg, user_id):
    if not msg.photo:
        bot.send_message(msg.chat.id, "❌ <b>Erro:</b> Envie uma foto com legenda.", parse_mode='HTML')
        return
    
    foto = msg.photo[-1].file_id
    legenda = msg.caption if msg.caption else ""
    
    try:
        bot.send_photo(int(user_id), foto, caption=legenda, parse_mode='HTML')
        bot.send_message(
            msg.chat.id, 
            f"✅ <b>Imagem enviada com sucesso para o usuário {user_id}!</b>",
            parse_mode='HTML'
        )
    except Exception as e:
        bot.send_message(
            msg.chat.id, 
            f"❌ <b>Não foi possível enviar a imagem.</b>\n\nErro: {str(e)}",
            parse_mode='HTML'
        )

# ==================== ENVIAR COMPROVANTE COM BOTÃO ====================

@bot.callback_query_handler(func=lambda c: c.data == "admin_comprovante")
def admin_comprovante(call):
    msg = bot.send_message(
        call.from_user.id,
        "📱 <b>Envio de Notificação com Botão - Recarga Fly</b>\n\nDigite os dados no seguinte formato:\n\n<code>ID_USUÁRIO|NÚMERO|VALOR|OPERADORA</code>\n\n<b>Exemplo:</b>\n<code>7507780755|11940180775|20|CLARO</code>\n\n<b>Campos:</b>\n• ID_USUÁRIO: ID do cliente no Telegram\n• NÚMERO: Telefone recarregado (com DDD)\n• VALOR: Valor da recarga\n• OPERADORA: CLARO ou TIM\n\nSe não quiser informar algum campo, use 0 (exemplo: ID|0|20|CLARO)\n\nApós o envio, o cliente receberá uma mensagem com botão de confirmação.\n\n<b>Observação:</b> O comprovante em imagem deve ser enviado separadamente via broadcast ou mensagem individual.",
        parse_mode='HTML'
    )
    bot.register_next_step_handler(msg, processar_envio_comprovante)

def processar_envio_comprovante(msg):
    try:
        partes = msg.text.split('|')
        
        if len(partes) < 4:
            bot.send_message(msg.chat.id, "❌ <b>Formato inválido!</b>\n\nUtilize: ID|NÚMERO|VALOR|OPERADORA\n\nExemplo: 7507780755|11940180775|20|CLARO", parse_mode='HTML')
            return
        
        user_id = int(partes[0])
        numero = partes[1] if partes[1] != '0' else None
        valor = partes[2] if partes[2] != '0' else None
        operadora = partes[3] if partes[3] != '0' else None
        
        enviar_mensagem_com_botao(user_id, numero, valor, operadora)
        
        bot.send_message(
            msg.chat.id,
            f"✅ <b>Notificação enviada com sucesso para o usuário {user_id}!</b>\n\n"
            f"📱 Número: {numero or 'Não informado'}\n"
            f"💰 Valor: R$ {valor or '--'}\n"
            f"📡 Operadora: {operadora or 'Não informada'}\n\n"
            f"📸 <b>Próximo passo:</b> Envie a imagem do comprovante separadamente usando a opção de mensagem individual ou broadcast.\n\n"
            f"O usuário já recebeu um botão de confirmação para registrar o recebimento da notificação.",
            parse_mode='HTML'
        )
    except ValueError:
        bot.send_message(msg.chat.id, "❌ <b>ID inválido!</b>\n\nDigite um número de ID válido.", parse_mode='HTML')
    except Exception as e:
        bot.send_message(msg.chat.id, f"❌ <b>Erro ao enviar notificação:</b>\n\n{str(e)}", parse_mode='HTML')

# ==================== COMANDO PARA VER ID ====================

@bot.message_handler(commands=['id'])
def show_id(msg):
    bot.reply_to(
        msg,
        f"🆔 <b>Seu identificador único no sistema Recarga Fly é:</b>\n\n<code>{msg.from_user.id}</code>\n\n💡 Informe este número ao suporte sempre que precisar de assistência.",
        parse_mode='HTML'
    )

# ==================== CONFIGURAR COMANDOS DO MENU ====================

def configurar_comandos():
    """Configura os comandos que aparecem no menu do bot (botão /)"""
    
    comandos = [
        telebot.types.BotCommand("start", "Iniciar o bot"),
        telebot.types.BotCommand("id", "Identificador"),
        telebot.types.BotCommand("admin", "Painel De Controle")
    ]
    
    # Remove comandos antigos (opcional)
    bot.delete_my_commands()
    
    # Define os novos comandos
    bot.set_my_commands(comandos)
    
    print("✅ Comandos configurados: /start, /id, /admin")
    
configurar_comandos()

# ==================== INÍCIO DO BOT ====================

print("=" * 50)
print("🚀 Recarga Fly Bot Iniciado!")
print(f"📅 Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
print("✅ Sistema ativado e funcionando perfeitamente.")
print("📱 Bot pronto para receber mensagens!")
print("=" * 50)

bot.infinity_polling()