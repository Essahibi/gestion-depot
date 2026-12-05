from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

db = SQLAlchemy()

# 1. المنتجات (المستودع المركزي الخاص بك)
class Produit(db.Model):
    __tablename__ = "produits"
    id = db.Column(db.Integer, primary_key=True)
    produit = db.Column(db.String(80), nullable=False, unique=True)
    designation = db.Column(db.String(200), nullable=True)
    famille = db.Column(db.String(100))
    prix_promo = db.Column(db.Float, nullable=False)   # ثمن التفضيل للوسطاء
    prix_vente = db.Column(db.Float, nullable=False)   # ثمن البيع للعملاء
    quantite_propre = db.Column(db.Integer, default=0) # مخزونك الخاص
    image = db.Column(db.String(200), nullable=True)
    date_creation = db.Column(db.DateTime, default=datetime.now)

# 2. الوسطاء (الأطراف الثالثة)
class Tiers(db.Model):
    __tablename__ = "tiers"
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(150), nullable=False)
    telephone = db.Column(db.String(50))
    solde = db.Column(db.Float, default=0.0) # الرصيد المستحق عليه
    date_creation = db.Column(db.DateTime, default=datetime.now)

# 3. مستخدمو النظام (أنت والوسطاء)
class Utilisateur(db.Model, UserMixin):
    __tablename__ = "utilisateurs"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="admin") # admin / tiers
    tiers_id = db.Column(db.Integer, db.ForeignKey("tiers.id"), nullable=True)

    tiers = db.relationship("Tiers")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# 4. مخزون الوسطاء (السلع الموجودة عند كل طرف ثالث مع أسعاره الخاصة)
class StockTiers(db.Model):
    __tablename__ = "stock_tiers"
    id = db.Column(db.Integer, primary_key=True)
    tiers_id = db.Column(db.Integer, db.ForeignKey("tiers.id"), nullable=False)
    produit_id = db.Column(db.Integer, db.ForeignKey("produits.id"), nullable=False)
    quantite = db.Column(db.Integer, default=0)
    prix_promo = db.Column(db.Float, nullable=True) # الثمن التفضيلي الخاص بهذا الوسيط
    prix_vente = db.Column(db.Float, nullable=True) # ثمن البيع الخاص بهذا الوسيط

    tiers = db.relationship("Tiers")
    produit = db.relationship("Produit")
# 5. العملاء (للبيع المباشر الخاص بك)
class Client(db.Model):
    __tablename__ = "clients"
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(150), nullable=False)
    telephone = db.Column(db.String(50))
    solde = db.Column(db.Float, default=0.0) # ديون العملاء
    date_creation = db.Column(db.DateTime, default=datetime.now)

# 6. الفواتير (بيع وشراء)
class Facture(db.Model):
    __tablename__ = "factures"
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(50), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=True)
    type = db.Column(db.String(20), nullable=False) # VENTE / ACHAT
    statut = db.Column(db.String(20), default="Payée") # Payée / Crédit
    total = db.Column(db.Float, nullable=False, default=0.0)
    date_facture = db.Column(db.DateTime, default=datetime.now)

    client = db.relationship("Client")
    lignes = db.relationship("LigneFacture", backref="facture", cascade="all, delete-orphan")

# 7. تفاصيل الفاتورة
class LigneFacture(db.Model):
    __tablename__ = "lignes_facture"
    id = db.Column(db.Integer, primary_key=True)
    facture_id = db.Column(db.Integer, db.ForeignKey("factures.id"), nullable=False)
    produit_id = db.Column(db.Integer, db.ForeignKey("produits.id"), nullable=False)
    quantite = db.Column(db.Integer, nullable=False)
    prix_unitaire = db.Column(db.Float, nullable=False)
    sous_total = db.Column(db.Float, nullable=False)

    produit = db.relationship("Produit")

# 8. حركات البيع والشراء للوسطاء
class MouvementTiers(db.Model):
    __tablename__ = "mouvements_tiers"
    id = db.Column(db.Integer, primary_key=True)
    tiers_id = db.Column(db.Integer, db.ForeignKey("tiers.id"), nullable=False)
    produit_id = db.Column(db.Integer, db.ForeignKey("produits.id"), nullable=False)
    type = db.Column(db.String(20), nullable=False) # VENTE / RETOUR
    quantite = db.Column(db.Integer, nullable=False)
    prix_unitaire = db.Column(db.Float, nullable=False)
    montant = db.Column(db.Float, nullable=False)
    date_mouvement = db.Column(db.DateTime, default=datetime.now)

    tiers = db.relationship("Tiers")
    produit = db.relationship("Produit")

# 9. المدفوعات (تسديدات الوسطاء أو العملاء)
class Paiement(db.Model):
    __tablename__ = "paiements"
    id = db.Column(db.Integer, primary_key=True)
    tiers_id = db.Column(db.Integer, db.ForeignKey("tiers.id"), nullable=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id"), nullable=True)
    montant = db.Column(db.Float, nullable=False)
    methode = db.Column(db.String(50), default="Espèces") # Espèces, Chèque, Virement
    note = db.Column(db.String(300))
    date_paiement = db.Column(db.DateTime, default=datetime.now)

    tiers = db.relationship("Tiers")
    client = db.relationship("Client")