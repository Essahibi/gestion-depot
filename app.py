from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, Produit, Utilisateur, Tiers, StockTiers, MouvementTiers, Paiement, Client, Facture, LigneFacture
import os, uuid, pandas as pd
from PIL import Image
from datetime import datetime

app = Flask(__name__)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "gestion.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "change-moi-plus-tard"
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'images')

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return Utilisateur.query.get(int(user_id))

@app.route("/")
def accueil():
    return render_template("accueil.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = Utilisateur.query.filter_by(username=request.form["username"]).first()
        if user and user.check_password(request.form["password"]):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("بيانات الدخول خاطئة", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("accueil"))

# ============ لوحة التحكم ============
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "admin":
        return render_template("dashboard.html", user=current_user)
    else:
        tiers = current_user.tiers
        stocks = StockTiers.query.filter_by(tiers_id=tiers.id).all()
        
        # 1. قيمة المخزون الحالي (البضاعة المتبقية)
        valeur_stock_actuel = sum(s.quantite * (s.prix_promo or s.produit.prix_promo) for s in stocks if s.quantite > 0)
        
        # 2. إجمالي المبيعات والمرتجعات
        ventes = MouvementTiers.query.filter_by(tiers_id=tiers.id, type="VENTE").all()
        retours = MouvementTiers.query.filter_by(tiers_id=tiers.id, type="RETOUR").all()
        valeur_ventes = sum(m.montant for m in ventes)
        valeur_retours = sum(m.montant for m in retours) # ستكون بالسالب
        
        # 3. إجمالي التسليمات = (المخزون الحالي) + (المبيعات) - (المرتجعات)
        # لأن كل ما سلمناه له إما بقي في المخزون أو بيع أو أرجع
        valeur_totale_livraisons = valeur_stock_actuel + valeur_ventes - valeur_retours
        
        # 4. المدفوعات (ما تم أداؤه)
        paiements = Paiement.query.filter_by(tiers_id=tiers.id).all()
        total_paye = sum(p.montant for p in paiements)
        
        # 5. الرصيد = المبيعات - المدفوعات
        solde_actuel = valeur_ventes + valeur_retours - total_paye

        return render_template("tiers_dashboard.html", 
                               user=current_user, tiers=tiers, stocks=stocks,
                               valeur_stock_actuel=valeur_stock_actuel,
                               valeur_totale_livraisons=valeur_totale_livraisons,
                               valeur_ventes=valeur_ventes,
                               total_paye=total_paye,
                               solde_actuel=solde_actuel)
# ============ إدارة المنتجات (المخزون الخاص) ============
@app.route("/produits")
@login_required
def produits():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    return render_template("produits.html", produits=Produit.query.all())

@app.route("/produits/ajouter", methods=["GET", "POST"])
@login_required
def ajouter_produit():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    if request.method == "POST":
        try:
            ref = request.form["produit"].strip()
            image_filename = None
            if "image" in request.files:
                file = request.files["image"]
                if file.filename != "":
                    ext = file.filename.rsplit('.', 1)[1].lower()
                    image_filename = f"{uuid.uuid4().hex}.{ext}"
                    img = Image.open(file)
                    img.thumbnail((500, 500))
                    img.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

            p = Produit(
                produit=ref, designation=request.form.get("designation"),
                famille=request.form.get("famille"),
                prix_promo=float(request.form["prix_promo"]),
                prix_vente=float(request.form["prix_vente"]),
                quantite_propre=int(request.form.get("quantite_propre") or 0),
                image=image_filename
            )
            db.session.add(p)
            db.session.commit()
            flash("تمت الإضافة", "success")
        except Exception as e:
            flash(f"خطأ: {e}", "danger")
    return render_template("produit_form.html", produit=None)

# ============ استيراد المنتجات من Excel ============
@app.route("/produits/importer", methods=["GET", "POST"])
@login_required
def importer_produits():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    
    if request.method == "POST":
        try:
            df = pd.read_excel(request.files["file"]).dropna(how='all')
            cols = {str(c).strip().lower(): c for c in df.columns}
            
            col_produit = cols.get("produit", cols.get("designation"))
            col_designation = cols.get("designation")
            col_famille = cols.get("famille", cols.get("famille "))
            col_promo = cols.get("prix promo", cols.get("prix_promo"))
            col_vente = cols.get("prix vente", cols.get("prix_vente"))
            col_qte = cols.get("quantite", cols.get("quantité", cols.get("qte")))
            
            ajoutes = 0
            for index, row in df.iterrows():
                try:
                    ref = str(row[col_produit]).strip() if col_produit and pd.notna(row[col_produit]) else f"P-{index+1:03d}"
                    designation = str(row[col_designation]).strip() if col_designation and pd.notna(row[col_designation]) else None
                    famille = str(row[col_famille]).strip() if col_famille and pd.notna(row[col_famille]) else "DIVERS"
                    prix_promo = float(row[col_promo]) if col_promo and pd.notna(row[col_promo]) else 0.0
                    prix_vente = float(row[col_vente]) if col_vente and pd.notna(row[col_vente]) else 0.0
                    qte = int(float(row[col_qte])) if col_qte and pd.notna(row[col_qte]) else 0
                except:
                    continue
                
                if not ref or ref == "nan": continue

                p = Produit.query.filter_by(produit=ref).first()
                if p:
                    p.designation = designation or p.designation
                    p.famille = famille or p.famille
                    p.prix_promo = prix_promo
                    p.prix_vente = prix_vente
                else:
                    db.session.add(Produit(
                        produit=ref, designation=designation, famille=famille,
                        prix_promo=prix_promo, prix_vente=prix_vente,
                        quantite_propre=qte
                    ))
                    ajoutes += 1
            db.session.commit()
            flash(f"تم استيراد {ajoutes} منتج جديد وتحديث الباقي", "success")
            return redirect(url_for("produits"))
        except Exception as e:
            flash(f"خطأ: {e}", "danger")
            
    return render_template("import_excel.html")

@app.route("/produits/modifier/<int:id>", methods=["GET", "POST"])
@login_required
def modifier_produit(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    p = Produit.query.get_or_404(id)
    if request.method == "POST":
        try:
            p.produit = request.form["produit"].strip()
            p.designation = request.form.get("designation", "").strip() or None
            p.famille = request.form.get("famille", "").strip()
            p.prix_promo = float(request.form["prix_promo"])
            p.prix_vente = float(request.form["prix_vente"])
            db.session.commit()
            flash("تم تحديث المنتج", "success")
            return redirect(url_for("produits"))
        except Exception as e:
            flash(f"خطأ: {e}", "danger")
    return render_template("produit_form.html", produit=p)

@app.route("/produits/supprimer/<int:id>")
@login_required
def supprimer_produit(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    p = Produit.query.get_or_404(id)
    # التحقق من عدم وجود حركات أو مخزون مرتبط به
    if StockTiers.query.filter_by(produit_id=id).first() or LigneFacture.query.filter_by(produit_id=id).first():
        flash("لا يمكن حذف منتج له حركات أو مخزون مرتبط.", "danger")
        return redirect(url_for("produits"))
    nom = p.produit
    db.session.delete(p)
    db.session.commit()
    flash(f"تم حذف المنتج: {nom}", "info")
    return redirect(url_for("produits"))

# ============ إدارة الوسطاء (Tiers) ============
@app.route("/tiers", methods=["GET", "POST"])
@login_required
def gerer_tiers():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    if request.method == "POST":
        nom = request.form["nom"]
        tel = request.form.get("telephone")
        t = Tiers(nom=nom, telephone=tel)
        db.session.add(t)
        db.session.commit()
        
        username = request.form["username"]
        password = request.form["password"]
        if not Utilisateur.query.filter_by(username=username).first():
            u = Utilisateur(username=username, role="tiers", tiers_id=t.id)
            u.set_password(password)
            db.session.add(u)
            db.session.commit()
            flash(f"تم إنشاء الطرف {nom} وحسابه", "success")
        else:
            flash("اسم المستخدم موجود", "danger")
        return redirect(url_for("gerer_tiers"))
    return render_template("tiers_list.html", tiers=Tiers.query.all())

@app.route("/tiers/<int:id>/stock", methods=["GET", "POST"])
@login_required
def stock_tiers(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    tiers = Tiers.query.get_or_404(id)
    if request.method == "POST":
        produit_id = int(request.form["produit_id"])
        qte = int(request.form["quantite"])
        st = StockTiers.query.filter_by(tiers_id=tiers.id, produit_id=produit_id).first()
        if st: st.quantite += qte
        else: db.session.add(StockTiers(tiers_id=tiers.id, produit_id=produit_id, quantite=qte))
        db.session.commit()
        flash("تم تحديث مخزون الوسيط", "success")
        return redirect(url_for("stock_tiers", id=id))
    
    stocks = StockTiers.query.filter_by(tiers_id=id).all()
    
    # حساب القيمة الإجمالية للمخزون
    total_valeur = sum(s.quantite * (s.prix_promo or s.produit.prix_promo) for s in stocks if s.quantite > 0)
    
    return render_template("tiers_stock.html", 
                           tiers=tiers, 
                           stocks=stocks, 
                           produits=Produit.query.all(),
                           total_valeur=total_valeur)
# ============ تسليم متعدد للوسيط ============
@app.route("/tiers/<int:id>/livraison", methods=["GET", "POST"])
@login_required
def livraison_tiers(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    tiers = Tiers.query.get_or_404(id)
    produits = Produit.query.all()

    if request.method == "POST":
        produits_ids = request.form.getlist("produit_id[]")
        quantites = request.form.getlist("quantite[]")
        prix_promos = request.form.getlist("prix_promo[]")
        prix_ventes = request.form.getlist("prix_vente[]")
        
        try:
            count = 0
            for p_id, qte, p_promo, p_vente in zip(produits_ids, quantites, prix_promos, prix_ventes):
                if not p_id or not qte: continue
                qte = int(qte)
                if qte <= 0: continue
                
                # البحث عن المخزون الحالي
                stock = StockTiers.query.filter_by(tiers_id=id, produit_id=int(p_id)).first()
                if stock:
                    stock.quantite += qte
                    # تحديث الأسعار إذا تم إدخالها
                    if p_promo: stock.prix_promo = float(p_promo)
                    if p_vente: stock.prix_vente = float(p_vente)
                else:
                    # إنشاء سجل جديد بالأسعار الخاصة
                    db.session.add(StockTiers(
                        tiers_id=id, produit_id=int(p_id), quantite=qte,
                        prix_promo=float(p_promo) if p_promo else None,
                        prix_vente=float(p_vente) if p_vente else None
                    ))
                count += 1
            db.session.commit()
            flash(f"تم تسليم {count} منتج للوسيط {tiers.nom}", "success")
        except Exception as e:
            flash(f"خطأ: {e}", "danger")
        
        return redirect(url_for("livraison_tiers", id=id))

    # تحويل البيانات لـ JSON للجافاسكريبت
    produits_json = [{"id": p.id, "produit": p.produit, "designation": p.designation or "", "prix_promo": p.prix_promo, "prix_vente": p.prix_vente} for p in produits]
    return render_template("livraison_tiers.html", tiers=tiers, produits=produits, produits_json=produits_json)

# ============ استيراد التسليم من Excel ============
@app.route("/tiers/<int:id>/livraison/importer", methods=["POST"])
@login_required
def importer_livraison(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    if "file" not in request.files: return redirect(url_for("livraison_tiers", id=id))
    
    try:
        df = pd.read_excel(request.files["file"]).dropna(how='all')
        cols = {str(c).strip().lower(): c for c in df.columns}
        
        col_produit = cols.get("produit") or cols.get("designation")
        col_qte = cols.get("quantite") or cols.get("quantité") or cols.get("qte")
        col_promo = cols.get("prix_promo") or cols.get("prix promo")
        col_vente = cols.get("prix_vente") or cols.get("prix vente")

        if not col_produit or not col_qte:
            raise ValueError("الأعمدة المطلوبة: Produit و Quantite")

        count = 0
        for _, row in df.iterrows():
            if pd.notna(row[col_produit]) and pd.notna(row[col_qte]):
                ref = str(row[col_produit]).strip()
                qte = int(float(row[col_qte]))
                
                # البحث عن المنتج بالكود (Produit)
                p = Produit.query.filter_by(produit=ref).first()
                if p and qte > 0:
                    stock = StockTiers.query.filter_by(tiers_id=id, produit_id=p.id).first()
                    p_promo = float(row[col_promo]) if col_promo and pd.notna(row[col_promo]) else p.prix_promo
                    p_vente = float(row[col_vente]) if col_vente and pd.notna(row[col_vente]) else p.prix_vente
                    
                    if stock:
                        stock.quantite += qte
                        stock.prix_promo = p_promo
                        stock.prix_vente = p_vente
                    else:
                        db.session.add(StockTiers(tiers_id=id, produit_id=p.id, quantite=qte, prix_promo=p_promo, prix_vente=p_vente))
                    count += 1
        db.session.commit()
        flash(f"تم تسليم {count} منتج للوسيط من ملف الإكسل", "success")
    except Exception as e:
        flash(f"خطأ في الملف: {e}", "danger")
    
    return redirect(url_for("livraison_tiers", id=id))

# ============ تعديل الوسيط ============
@app.route("/tiers/modifier/<int:id>", methods=["GET", "POST"])
@login_required
def modifier_tiers(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    tiers = Tiers.query.get_or_404(id)
    
    # البحث عن حساب المستخدم المرتبط بهذا الوسيط
    user = Utilisateur.query.filter_by(tiers_id=id).first()

    if request.method == "POST":
        try:
            # 1. تحديث بيانات الوسيط
            tiers.nom = request.form["nom"]
            tiers.telephone = request.form.get("telephone")
            
            # 2. تحديث بيانات الحساب (إذا وُجد)
            if user:
                new_username = request.form.get("username", "").strip()
                new_password = request.form.get("password", "").strip()

                # التحقق من عدم تكرار اسم المستخدم (إذا تم تغييره)
                if new_username and new_username != user.username:
                    if Utilisateur.query.filter_by(username=new_username).first():
                        raise ValueError("اسم المستخدم الجديد موجود مسبقاً")
                    user.username = new_username

                # تغيير كلمة السر إذا تم إدخال واحدة جديدة
                if new_password:
                    if len(new_password) < 4:
                        raise ValueError("كلمة السر يجب أن تكون 4 أحرف على الأقل")
                    user.set_password(new_password)

            db.session.commit()
            flash("✅ تم تحديث بيانات الوسيط وحسابه بنجاح", "success")
            return redirect(url_for("gerer_tiers"))
        except ValueError as e:
            flash(f"خطأ: {e}", "danger")
        except Exception as e:
            flash(f"خطأ غير متوقع: {e}", "danger")

    return render_template("tiers_form.html", tiers=tiers, user=user)
# ============ حذف الوسيط ============
@app.route("/tiers/supprimer/<int:id>")
@login_required
def supprimer_tiers(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    tiers = Tiers.query.get_or_404(id)
    
    # التحقق من عدم وجود حركات أو مخزون
    if StockTiers.query.filter_by(tiers_id=id).first() or MouvementTiers.query.filter_by(tiers_id=id).first() or Paiement.query.filter_by(tiers_id=id).first():
        flash("لا يمكن حذف وسيط له حركات أو مخزون مسجل.", "danger")
        return redirect(url_for("gerer_tiers"))
        
    # حذف حساب المستخدم المرتبط
    Utilisateur.query.filter_by(tiers_id=id).delete()
    db.session.delete(tiers)
    db.session.commit()
    flash(f"تم حذف الوسيط: {tiers.nom}", "info")
    return redirect(url_for("gerer_tiers"))

# ============ العمليات للوسطاء (بيع/إرجاع) ============
@app.route("/operations", methods=["GET", "POST"])
@login_required
def operations():
    tiers_id = request.args.get("tiers_id") if current_user.role == "admin" else current_user.tiers_id
    if not tiers_id: return redirect(url_for("gerer_tiers"))
    tiers = Tiers.query.get(tiers_id)
    
    if request.method == "POST":
        try:
            produit_id = int(request.form["produit_id"])
            type_op = request.form["type"]
            qte = int(request.form["quantite"])
            stock = StockTiers.query.filter_by(tiers_id=tiers_id, produit_id=produit_id).first()
            produit = Produit.query.get(produit_id)
            
            if not stock or stock.quantite < qte: raise ValueError("المخزون غير كافٍ")

            prix_vente_unitaire = stock.prix_promo if stock.prix_promo else produit.prix_promo
            
            if type_op == "VENTE":
                stock.quantite -= qte
                montant = prix_vente_unitaire * qte
                tiers.solde += montant
            else:
                stock.quantite += qte
                montant = -(prix_vente_unitaire * qte)
                tiers.solde += montant

            db.session.add(MouvementTiers(tiers_id=tiers_id, produit_id=produit_id, type=type_op, quantite=qte, prix_unitaire=prix_vente_unitaire, montant=montant))
            db.session.commit()
            flash("تمت العملية", "success")
        except Exception as e:
            flash(f"خطأ: {e}", "danger")
        return redirect(url_for("operations", tiers_id=tiers_id))
        
    stocks = StockTiers.query.filter_by(tiers_id=tiers_id).all()
    
    # تجهيز قائمة بالمنتجات وبياناتها (بما فيها مسار الصورة) للجافاسكريبت
    produits_data = []
    for s in stocks:
        if s.quantite > 0:
            produits_data.append({
                "id": s.produit_id,
                "produit": s.produit.produit,
                "designation": s.produit.designation or "",
                "quantite": s.quantite,
                "image": s.produit.image or "" # مسار الصورة (أو فارغ)
            })
            
    return render_template("operations.html", tiers=tiers, stocks=stocks, produits_data=produits_data)

# ============ إدارة العملاء والفواتير (بيع مباشر) ============
@app.route("/clients", methods=["GET", "POST"])
@login_required
def clients():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    if request.method == "POST":
        db.session.add(Client(nom=request.form["nom"], telephone=request.form.get("telephone")))
        db.session.commit()
        return redirect(url_for("clients"))
    return render_template("clients.html", clients=Client.query.all())


@app.route("/facture/nouvelle", methods=["GET", "POST"])
@login_required
def nouvelle_facture():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    if request.method == "POST":
        data = request.get_json()
        try:
            client_id = data.get("client_id")
            type_facture = data.get("type", "VENTE")
            statut = data.get("statut", "Payée")
            lignes = data.get("lignes", [])
            
            numero = f"F-{datetime.now().strftime('%Y%m')}-{Facture.query.count()+1:04d}"
            total = sum(l["quantite"] * l["prix"] for l in lignes)
            facture = Facture(numero=numero, client_id=client_id or None, type=type_facture, statut=statut, total=total)
            db.session.add(facture)
            db.session.flush()

            for l in lignes:
                p = Produit.query.get(l["produit_id"])
                if type_facture == "VENTE": p.quantite_propre -= l["quantite"]
                else: p.quantite_propre += l["quantite"]
                db.session.add(LigneFacture(facture_id=facture.id, produit_id=p.id, quantite=l["quantite"], prix_unitaire=l["prix"], sous_total=l["quantite"]*l["prix"]))

            if statut == "Crédit" and client_id:
                client = Client.query.get(client_id)
                client.solde += total if type_facture == "VENTE" else -total

            db.session.commit()
            return jsonify({"success": True, "numero": numero})
        except Exception as e:
            db.session.rollback()
            return jsonify({"success": False, "message": str(e)}), 500
    return render_template("facture.html", produits=Produit.query.all(), clients=Client.query.all())

@app.route("/client/payer/<int:client_id>", methods=["POST"])
@login_required
def payer_client(client_id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    client = Client.query.get_or_404(client_id)
    try:
        montant = float(request.form["montant"])
        client.solde -= montant
        db.session.add(Paiement(client_id=client_id, montant=montant, methode=request.form["methode"], note=request.form.get("note")))
        db.session.commit()
        flash("تم تسجيل الدفعة", "success")
    except Exception as e:
        flash(f"خطأ: {e}", "danger")
    return redirect(url_for("clients"))

# ============ كشف حساب الوسطاء ============
@app.route("/tiers/<int:id>/solde")
@login_required
def solde_tiers(id):
    if current_user.role == "tiers" and current_user.tiers_id != id: return redirect(url_for("dashboard"))
    tiers = Tiers.query.get_or_404(id)
    return render_template("solde_tiers.html", tiers=tiers, 
                           mouvements=MouvementTiers.query.filter_by(tiers_id=id).order_by(MouvementTiers.date_mouvement.desc()).all(),
                           paiements=Paiement.query.filter_by(tiers_id=id).order_by(Paiement.date_paiement.desc()).all())

# ============ عرض قائمة الفواتير ============
@app.route("/factures")
@login_required
def liste_factures():
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    
    # جلب كل الفواتير مرتبة من الأحدث للأقدم
    factures = Facture.query.order_by(Facture.date_facture.desc()).all()
    return render_template("liste_factures.html", factures=factures)

# ============ تغيير كلمة السر ============
@app.route("/changer_mot_de_passe", methods=["GET", "POST"])
@login_required
def changer_mot_de_passe():
    if request.method == "POST":
        ancien_mdp = request.form["ancien_mdp"]
        nouveau_mdp = request.form["nouveau_mdp"]
        confirmation = request.form["confirmation"]

        # 1. التحقق من كلمة السر القديمة
        if not current_user.check_password(ancien_mdp):
            flash("كلمة السر القديمة غير صحيحة", "danger")
            return redirect(url_for("changer_mot_de_passe"))

        # 2. التحقق من تطابق كلمتي السر الجديدتين
        if nouveau_mdp != confirmation:
            flash("كلمتا السر الجديدتان غير متطابقتين", "danger")
            return redirect(url_for("changer_mot_de_passe"))

        # 3. التحقق من طول كلمة السر
        if len(nouveau_mdp) < 4:
            flash("كلمة السر الجديدة يجب أن تكون 4 أحرف على الأقل", "danger")
            return redirect(url_for("changer_mot_de_passe"))

        # 4. حفظ كلمة السر الجديدة
        current_user.set_password(nouveau_mdp)
        db.session.commit()
        flash("✅ تم تغيير كلمة السر بنجاح!", "success")
        return redirect(url_for("dashboard"))

    return render_template("changer_mdp.html")

# ============ عرض تفاصيل فاتورة معينة ============
@app.route("/facture/<int:id>")
@login_required
def detail_facture(id):
    if current_user.role != "admin": return redirect(url_for("dashboard"))
    
    facture = Facture.query.get_or_404(id)
    return render_template("detail_facture.html", facture=facture)

def creer_admin_si_absent():
    if not Utilisateur.query.filter_by(username="admin").first():
        admin = Utilisateur(username="admin", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()

# ============ API لجلب بيانات المنتج للفاتورة ============
@app.route("/api/produit/<int:id>")
@login_required
def api_produit(id):
    p = Produit.query.get_or_404(id)
    return jsonify({
        "id": p.id, 
        "produit": p.produit, 
        "designation": p.designation, 
        "prix_vente": p.prix_vente, 
        "image": p.image
    })
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        creer_admin_si_absent()
    app.run(debug=True, host="0.0.0.0", port=5000)