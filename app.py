from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_wtf.csrf import CSRFProtect
from config import DevelopmentConfig
from models import db, Pizza, Cliente, Pedido, DetallePedido
import forms
import datetime

app = Flask(__name__)
app.config.from_object(DevelopmentConfig)
db.init_app(app)
csrf = CSRFProtect(app)

PRECIOS_TAMANO = {'Chica': 40, 'Mediana': 80, 'Grande': 120}
PRECIOS_INGREDIENTES = {'Jamon': 10, 'Piña': 10, 'Champiñones': 10}

def calcular_subtotal(tamano, ingredientes_seleccionados, cantidad):
    precio_base = PRECIOS_TAMANO[tamano]
    precio_ingredientes = sum(PRECIOS_INGREDIENTES[ing] for ing in ingredientes_seleccionados)
    return (precio_base + precio_ingredientes) * cantidad

def formatear_ingredientes(ingredientes_lista):
    return ', '.join(ingredientes_lista)

def calcular_total_pedido(detalles):
    total = 0
    for detalle in detalles:
        total += detalle['subtotal']
    return total

@app.route("/")
@app.route("/index")
def index():
    session.pop('pedido_temporal', None)
    session.pop('cliente_data', None)
    return render_template("index.html")

@app.route("/nuevo_pedido", methods=['GET', 'POST'])
def nuevo_pedido():
    cliente_form = forms.ClienteForm()
    
    if cliente_form.validate_on_submit():
        session['cliente_data'] = {
            'nombre': cliente_form.nombre.data,
            'direccion': cliente_form.direccion.data,
            'telefono': cliente_form.telefono.data,
            'fecha': cliente_form.fecha.data.strftime('%Y-%m-%d')
        }
        session['pedido_temporal'] = []
        flash('Datos del cliente guardados. Ahora agrega las pizzas.', 'success')
        return redirect(url_for('armar_pedido'))
        
    return render_template("pedido.html", form=cliente_form, etapa='cliente')

@app.route("/armar_pedido", methods=['GET', 'POST'])
def armar_pedido():
    if 'cliente_data' not in session:
        flash('Primero debes ingresar los datos del cliente.', 'warning')
        return redirect(url_for('nuevo_pedido'))
    
    pizza_form = forms.PizzaForm()
    pedido_temporal = session.get('pedido_temporal', [])
    
    if request.method == 'POST':
        if 'agregar' in request.form:
            ingredientes = []
            if 'ingrediente_jamon' in request.form:
                ingredientes.append('Jamon')
            if 'ingrediente_pinia' in request.form:
                ingredientes.append('Piña')
            if 'ingrediente_champ' in request.form:
                ingredientes.append('Champiñones')
            
            if not ingredientes:
                flash('Debes seleccionar al menos un ingrediente.', 'warning')
                return redirect(url_for('armar_pedido'))
            
            tamano = request.form.get('tamano')
            cantidad = int(request.form.get('cantidad', 1))
            
            if not tamano:
                flash('Debes seleccionar un tamaño.', 'warning')
                return redirect(url_for('armar_pedido'))
            
            subtotal = calcular_subtotal(tamano, ingredientes, cantidad)
            
            nuevo_item = {
                'id': len(pedido_temporal),
                'tamano': tamano,
                'ingredientes': formatear_ingredientes(ingredientes),
                'ingredientes_lista': ingredientes,
                'cantidad': cantidad,
                'subtotal': subtotal
            }
            pedido_temporal.append(nuevo_item)
            session['pedido_temporal'] = pedido_temporal
            flash('Pizza agregada', 'success')
            return redirect(url_for('armar_pedido'))
        
        elif 'quitar' in request.form:
            item_id = int(request.form.get('item_id'))
            pedido_temporal = [item for item in pedido_temporal if item['id'] != item_id]
            for i, item in enumerate(pedido_temporal):
                item['id'] = i
            session['pedido_temporal'] = pedido_temporal
            flash('Item eliminado del pedido.', 'info')
            return redirect(url_for('armar_pedido'))
        
        elif 'terminar' in request.form:
            if not pedido_temporal:
                flash('No puedes terminar un pedido sin pizzas.', 'danger')
                return redirect(url_for('armar_pedido'))
            
            total_pedido = calcular_total_pedido(pedido_temporal)
            cliente_data = session['cliente_data']
            
            cliente = Cliente(
                nombre=cliente_data['nombre'],
                direccion=cliente_data['direccion'],
                telefono=cliente_data['telefono']
            )
            db.session.add(cliente)
            db.session.flush()
            
            fecha_pedido = datetime.datetime.strptime(cliente_data['fecha'], '%Y-%m-%d')
            pedido = Pedido(
                id_cliente=cliente.id_cliente,
                fecha=fecha_pedido,
                total=total_pedido
            )
            db.session.add(pedido)
            db.session.flush()
            
            for item in pedido_temporal:
                pizza = Pizza.query.filter_by(
                    tamano=item['tamano'],
                    ingredientes=item['ingredientes']
                ).first()
                
                if not pizza:
                    precio_unitario = PRECIOS_TAMANO[item['tamano']] + sum(PRECIOS_INGREDIENTES[ing] for ing in item['ingredientes_lista'])
                    pizza = Pizza(
                        tamano=item['tamano'],
                        ingredientes=item['ingredientes'],
                        precio=precio_unitario
                    )
                    db.session.add(pizza)
                    db.session.flush()
                
                detalle = DetallePedido(
                    id_pedido=pedido.id_pedido,
                    id_pizza=pizza.id_pizza,
                    cantidad=item['cantidad'],
                    subtotal=item['subtotal']
                )
                db.session.add(detalle)
            
            db.session.commit()
            
            session.pop('pedido_temporal', None)
            session.pop('cliente_data', None)
            flash(f'✅ Pedido #{pedido.id_pedido} terminado. Total a pagar: ${total_pedido}', 'success')
            return redirect(url_for('index'))
    
    total_actual = calcular_total_pedido(pedido_temporal)
    
    fecha_seleccionada = datetime.datetime.strptime(session['cliente_data']['fecha'], '%Y-%m-%d').date()
    ventas_dia = db.session.query(Pedido).filter(
        db.func.date(Pedido.fecha) == fecha_seleccionada
    ).all()
    total_ventas_dia = sum(v.total for v in ventas_dia)
    
    return render_template("pedido.html", 
                           form=pizza_form, 
                           etapa='pizzas',
                           detalles=pedido_temporal,
                           total=total_actual,
                           ventas_dia=ventas_dia,
                           total_ventas_dia=total_ventas_dia)

@app.route("/consultas")
def consultas():
    return render_template("consultas.html")

@app.route("/ventas_dia", methods=['GET', 'POST'])
def ventas_dia():
    form = forms.ConsultaDiaForm()
    ventas = []
    dia_consultado = None
    total_dia = 0
    
    if form.validate_on_submit():
        dia_ingles = form.dia.data
        dia_consultado = dict(form.dia.choices).get(dia_ingles)
        
        # Hacer join con Cliente para obtener el nombre
        ventas = db.session.query(Pedido, Cliente).join(
            Cliente, Pedido.id_cliente == Cliente.id_cliente
        ).filter(
            db.func.DAYNAME(Pedido.fecha) == dia_ingles
        ).all()
        
        total_dia = sum(v[0].total for v in ventas)  # v[0] es el Pedido
        
        if not ventas:
            flash(f'No se encontraron ventas para los {dia_consultado}s.', 'info')
    
    return render_template("ventas_dia.html", 
                          form=form, 
                          ventas=ventas, 
                          dia=dia_consultado,
                          total=total_dia)

@app.route("/ventas_mes", methods=['GET', 'POST'])
def ventas_mes():
    form = forms.ConsultaMesForm()
    ventas = []
    mes_consultado = None
    total_mes = 0
    
    if form.validate_on_submit():
        mes_num = int(form.mes.data)
        mes_consultado = dict(form.mes.choices).get(form.mes.data)
        
        # Hacer join con Cliente para obtener el nombre
        ventas = db.session.query(Pedido, Cliente).join(
            Cliente, Pedido.id_cliente == Cliente.id_cliente
        ).filter(
            db.extract('month', Pedido.fecha) == mes_num
        ).all()
        
        total_mes = sum(v[0].total for v in ventas)  # v[0] es el Pedido
        
        if not ventas:
            flash(f'No se encontraron ventas para el mes de {mes_consultado}.', 'info')
    
    return render_template("ventas_mes.html", 
                          form=form, 
                          ventas=ventas, 
                          mes=mes_consultado, 
                          total=total_mes)
@app.route("/detalle_venta/<int:pedido_id>")
def detalle_venta(pedido_id):
    pedido = Pedido.query.get_or_404(pedido_id)
    cliente = Cliente.query.get(pedido.id_cliente)
    detalles = db.session.query(DetallePedido, Pizza).join(
        Pizza, DetallePedido.id_pizza == Pizza.id_pizza
    ).filter(DetallePedido.id_pedido == pedido_id).all()
    
    return render_template("detalle_venta.html", 
                          pedido=pedido, 
                          cliente=cliente,
                          detalles=detalles)

@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)