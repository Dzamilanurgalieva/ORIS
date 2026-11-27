import itertools
from flask import Flask, jsonify, request, abort

app = Flask(__name__)
notes = []
note_ids = itertools.count(1)


def find_note(note_id):
    return next((n for n in notes if n["id"] == note_id), None)


@app.get("/")
def index():
    return "<h1>Гостевая книга v2</h1>"


#3)
@app.get("/notes")
def list_notes():
    author_param = request.args.get("author")
    limit_param = request.args.get("limit", default="10")
    offset_param = request.args.get("offset", default="0")


    if not limit_param.isdigit():
        return jsonify(error="'limit' must be an integer"), 400
    limit = int(limit_param)

    if not (1 <= limit <= 100):
        return jsonify(error="'limit' must be between 1 and 100"), 400

    if not offset_param.isdigit():
        return jsonify(error="'offset' must be an integer"), 400
    offset = int(offset_param)
 
    if offset < 0:
        return jsonify(error="'offset' must be >= 0"), 400
    result = notes


    if author_param:
        result = [n for n in result if n["author"] == author_param]
    paginated_result = result[offset : offset + limit]
    return jsonify(paginated_result), 200



#1)
@app.post("/notes")
def create_note():
    data = request.get_json(silent=True)
    
    if not isinstance(data, dict):
        return jsonify(error="request body must be a JSON object"), 400
        

    author = data.get("author")
    text = data.get("text")
    
    #author
    if not isinstance(author, str) or not author.strip():
        return jsonify(error="field 'author' (non-empty string) is required"), 400
    #text
    if not isinstance(text, str) or not text.strip():
        return jsonify(error="field 'text' (non-empty string) is required"), 400
        
    #новая заметкк
    note = {
        "id": next(note_ids), 
        "author": author.strip(), 
        "text": text.strip()
    }

    notes.append(note)
    return jsonify(note), 201


@app.get("/notes/<int:note_id>")
def get_note(note_id):
    note = find_note(note_id)
    if note is None:
        #прерываем выполнение 
        abort(404)
    return jsonify(note)


#2)
@app.put("/notes/<int:note_id>")
def update_note(note_id):
    note = find_note(note_id)
    if note is None:
        return jsonify(error="not found"), 404
        
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="request body must be a JSON object"), 400
        
    author = data.get("author")
    text = data.get("text")
    


    if not isinstance(author, str) or not author.strip():
        return jsonify(error="field 'author' (non-empty string) is required"), 400
    if not isinstance(text, str) or not text.strip():
        return jsonify(error="field 'text' (non-empty string) is required"), 400
        
    note["author"] = author.strip()
    note["text"] = text.strip()
    
    return jsonify(note), 200



# 4)
@app.patch("/notes/<int:note_id>")
def patch_note(note_id):
    note = find_note(note_id)
    if note is None:
        return jsonify(error="not found"), 404
        
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="request body must be a JSON object"), 400

    if "author" not in data and "text" not in data:
        return jsonify(error="no fields to update (provide 'author' or 'text')"), 400

    if "author" in data:
        author = data["author"]
        if not isinstance(author, str) or not author.strip():
            return jsonify(error="field 'author' must be a non-empty string"), 400
        note["author"] = author.strip()

    if "text" in data:
        text = data["text"]
        if not isinstance(text, str) or not text.strip():
            return jsonify(error="field 'text' must be a non-empty string"), 400
        note["text"] = text.strip()

    return jsonify(note), 200


@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    note = find_note(note_id)
    if note is None:
        abort(404)

    notes.remove(note)
    return "", 204


@app.errorhandler(404)
def not_found(error):
    return jsonify(error="not found"), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify(error="method not allowed"), 405


if __name__ == "__main__":

    app.run(debug=True)