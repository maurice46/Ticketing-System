from models import db, Ticket, User

"""
CRUD Logic for tickets
Ticket ownership checks: ticket creator or admin user 
"""

VALID_STATUSES = {"open", "in_progress", "closed"}
MAX_TITLE_LEN = 120 # matches the String(120) column in models.py

def _is_admin(user):
    # user can be None if the account was deleted, so check that first
    return user is not None and user.role == "admin"

def is_owner_or_admin(ticket, user_id): # authorization
    user = db.session.get(User, user_id) # dont do "User.query.get(user_id)""
    if not user: return False
    # allowed if user created ticket or is an admin
    return ticket.creator_id == user_id or _is_admin(user)

def _ticket_to_dict(ticket): # one place that decides what a ticket looks like in JSON
    return {"id": ticket.id,
            "title": ticket.title,
            "description": ticket.description,
            "status": ticket.status,
            "creator_id": ticket.creator_id}

def _validate_title(title): # return (clean_title, error_message)
    if not isinstance(title, str):
        return None, "title must be a string"
    
    title = title.strip() # remove spaces at both ends

    if not title:
        return None, "title required"

    if len(title) > MAX_TITLE_LEN:
        return None, f"title must be at most {MAX_TITLE_LEN} characters"

    return title, None

def _validate_description(description): # optional
    if description is not None and not isinstance(description, str):
        return "description must be a string"
    return None

def _validate_status(status): 
    # check the type first: a list or dict can't be looked up in a set (typerror 500)
    if not isinstance(status, str) or status not in VALID_STATUSES:
        return f"status must be one of: {', '.join(sorted(VALID_STATUSES))}"
    return None





def create_ticket(data, creator_id): 
    # the token can outlive the account, so make sure the user still exists
    if not db.session.get(User, creator_id):
        return {"error": "user no longer exists"}, 401

    if not isinstance(data, dict) or "title" not in data:
        return {"error": "title required"}, 400

    title, error = _validate_title(data['title'])

    if error:
        return {"error": error}, 400

    description = data.get("description")
    error = _validate_description(description)

    if error:
        return {"error": error}, 400

    # status default is "open"
    ticket = Ticket(title=title, description=description, creator_id=creator_id)

    db.session.add(ticket)
    db.session.commit()

    return _ticket_to_dict(ticket), 201 # =created

def list_tickets(user_id): 
    user = db.session.get(User, user_id)

    if _is_admin(user):
        tickets = Ticket.query.all()
    else:
        tickets = Ticket.query.filter_by(creator_id=user_id).all()

    return [_ticket_to_dict(t) for t in tickets], 200

def get_ticket_by_id(ticket_id, user_id): 
    ticket = db.session.get(Ticket, ticket_id)

    if not ticket:
        return {"error": "not found"}, 404

    if not is_owner_or_admin(ticket, user_id):
        return {"error": "forbidden"}, 403

    return _ticket_to_dict(ticket), 200

def update_ticket(ticket_id, data, user_id): 
    ticket = db.session.get(Ticket, ticket_id)

    if not ticket:
        return {"error": "not found"}, 404
    
    if not is_owner_or_admin(ticket, user_id):
        return {"error": "forbidden"}, 403

    if not isinstance(data, dict):
        return {"error": "JSON object body required"}, 400

    # step 1: validate every field first, collecting the changes so a bad field never leaves the ticket half-updated
    changes = {}

    # update title 
    if "title" in data:
        title, error = _validate_title(data['title'])
        if error: return {"error": error}, 400
        changes["title"] = title

    # update description
    if "description" in data:
        error = _validate_description(data['description'])
        if error: return {"error": error}, 400
        changes["description"] = data['description']
    
    # update status
    if "status" in data:
        error = _validate_status(data['status'])
        if error: return {"error": error}, 400
        changes["status"] = data['status']

    # step 2: everything is valid, apply and save
    for field, value in changes.items():
        setattr(ticket, field, value)

    db.session.commit()
    return _ticket_to_dict(ticket), 200

def delete_ticket(ticket_id, user_id):
    ticket = db.session.get(Ticket, ticket_id)

    if not ticket:
        return {"error": "not found"}, 404
    
    if not is_owner_or_admin(ticket, user_id):
        return {"error": "forbidden"}, 403

    db.session.delete(ticket)
    db.session.commit()
    return "", 204 




