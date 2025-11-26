from flask import Blueprint, render_template, request, redirect, url_for, flash
from utils.helpers import getLoginDetails, parse
from utils.database import get_db_connection
from utils.auth_helpers import get_user_info
import sqlite3

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def root():
    # Lấy thông tin user
    loggedIn, firstName, noOfItems, userId = get_user_info()
    
    with get_db_connection() as conn:
        # Lấy danh mục
        categoryData = conn.execute('SELECT categoryId, name FROM categories').fetchall()
        
        # Lấy sản phẩm theo danh mục (giới hạn 4 sản phẩm mỗi danh mục)
        itemData = []
        for category in categoryData:
            products = conn.execute('''
                SELECT productId, name, price, description, image 
                FROM products 
                WHERE categoryId = ? AND stock > 0 
                LIMIT 4
            ''', (category[0],)).fetchall()
            
            if products:  # Chỉ thêm nếu có sản phẩm
                itemData.append(products)
    
    return render_template('home.html',
                         loggedIn=loggedIn,
                         firstName=firstName,
                         noOfItems=noOfItems,
                         categoryData=categoryData,
                         itemData=itemData)

@main_bp.route("/search")
def search():
    loggedIn, firstName, noOfItems = getLoginDetails()
    searchQuery = request.args.get('searchQuery', '').strip()
    
    if not searchQuery:
        flash("Vui lòng nhập từ khóa tìm kiếm!")
        return redirect(url_for('main.root'))
    
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT productId, name, price, description, image, stock 
                FROM products 
                WHERE name LIKE ? OR description LIKE ?
                ORDER BY name
            """, (f'%{searchQuery}%', f'%{searchQuery}%'))
            itemData = cur.fetchall()
            
            cur.execute('SELECT categoryId, name FROM categories')
            categoryData = cur.fetchall()
            
    except sqlite3.Error as e:
        print(f"Database error in search: {e}")
        flash("Lỗi khi tìm kiếm sản phẩm!")
        return redirect(url_for('main.root'))
    
    itemData = parse(itemData)
    
    try:
        return render_template('search_results.html', 
                             itemData=itemData, 
                             loggedIn=loggedIn, 
                             firstName=firstName, 
                             noOfItems=noOfItems, 
                             categoryData=categoryData,
                             searchQuery=searchQuery)
    except:
        return render_template('home.html', 
                             itemData=itemData, 
                             loggedIn=loggedIn, 
                             firstName=firstName, 
                             noOfItems=noOfItems, 
                             categoryData=categoryData,
                             searchQuery=searchQuery)

@main_bp.route("/displayCategory")
def displayCategory():
    loggedIn, firstName, noOfItems = getLoginDetails()
    categoryId = request.args.get("categoryId")
    
    if not categoryId:
        flash("Danh mục không tồn tại!")
        return redirect(url_for('main.root'))
    
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT products.productId, products.name, products.price, products.description, 
                       products.image, products.stock, categories.name 
                FROM products 
                JOIN categories ON products.categoryId = categories.categoryId 
                WHERE categories.categoryId = ?
            """, (categoryId,))
            data = cur.fetchall()
            
            cur.execute('SELECT categoryId, name FROM categories')
            categoryData = cur.fetchall()
    except sqlite3.Error as e:
        print(f"Database error in displayCategory: {e}")
        data = []
        categoryData = []
    
    categoryName = data[0][6] if data else "Danh mục không xác định"
    data = parse(data)
    return render_template('displayCategory.html', 
                         data=data, 
                         loggedIn=loggedIn, 
                         firstName=firstName, 
                         noOfItems=noOfItems, 
                         categoryName=categoryName,
                         categoryData=categoryData)

@main_bp.route("/productDescription")
def productDescription():
    loggedIn, firstName, noOfItems = getLoginDetails()
    productId = request.args.get('productId')
    
    if not productId:
        flash("Sản phẩm không tồn tại!")
        return redirect(url_for('main.root'))
    
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute('SELECT productId, name, price, description, image, stock FROM products WHERE productId = ?', 
                       (productId,))
            productData = cur.fetchone()
            
            if not productData:
                flash("Sản phẩm không tồn tại!")
                return redirect(url_for('main.root'))
                
    except sqlite3.Error as e:
        print(f"Database error in productDescription: {e}")
        flash("Lỗi khi tải thông tin sản phẩm!")
        return redirect(url_for('main.root'))
    
    return render_template("productDescription.html", 
                         data=productData, 
                         loggedIn=loggedIn, 
                         firstName=firstName, 
                         noOfItems=noOfItems)
