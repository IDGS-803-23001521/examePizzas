from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, RadioField, SubmitField, DateField, SelectField
from wtforms.validators import DataRequired, Length, NumberRange
import datetime

class ClienteForm(FlaskForm):
    nombre = StringField('Nombre', validators=[DataRequired(), Length(min=3, max=100)])
    direccion = StringField('Dirección', validators=[DataRequired(), Length(min=5, max=200)])
    telefono = StringField('Teléfono', validators=[DataRequired(), Length(min=8, max=20)])
    fecha = DateField('Fecha de Compra', format='%Y-%m-%d', validators=[DataRequired()])
    submit = SubmitField('Continuar con el Pedido')

class PizzaForm(FlaskForm):
    tamano = RadioField('Tamaño', 
                        choices=[('Chica', 'Chica $40'), ('Mediana', 'Mediana $80'), ('Grande', 'Grande $120')],
                        validators=[DataRequired()])
    cantidad = IntegerField('Num. de Pizzas', default=1, validators=[DataRequired(), NumberRange(min=1, max=100)])
    agregar = SubmitField('Agregar')

class ConsultaDiaForm(FlaskForm):
    dia = SelectField('Selecciona un Día', choices=[
        ('Monday', 'Lunes'), ('Tuesday', 'Martes'), ('Wednesday', 'Miércoles'),
        ('Thursday', 'Jueves'), ('Friday', 'Viernes'), ('Saturday', 'Sábado'), ('Sunday', 'Domingo')
    ], validators=[DataRequired()])
    consultar = SubmitField('Consultar Ventas')

class ConsultaMesForm(FlaskForm):
    mes = SelectField('Selecciona un Mes', choices=[
        ('1', 'Enero'), ('2', 'Febrero'), ('3', 'Marzo'), ('4', 'Abril'),
        ('5', 'Mayo'), ('6', 'Junio'), ('7', 'Julio'), ('8', 'Agosto'),
        ('9', 'Septiembre'), ('10', 'Octubre'), ('11', 'Noviembre'), ('12', 'Diciembre')
    ], validators=[DataRequired()])
    consultar = SubmitField('Consultar Ventas')