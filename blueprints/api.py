# from flask import Blueprint, request, jsonify, session
# from utils.chatbot import get_chatbot_response
# from utils.database import chatbot_logs
# import datetime

# api_bp = Blueprint('api', __name__)

# @api_bp.route('/chatbot', methods=['POST'])
# def chatbot():
#     data = request.get_json()
#     message = data.get('message', '')
    
#     response = get_chatbot_response(message)
    
#     # Log the interaction
#     log_entry = {
#         'user_id': session.get('user_id', 'anonymous'),
#         'message': message,
#         'response': response,
#         'timestamp': datetime.datetime.utcnow()
#     }
#     chatbot_logs.insert_one(log_entry)
    
#     return jsonify({'response': response})


from flask import Blueprint, request, jsonify, session
from utils.chatbot import get_chatbot_response

api_bp = Blueprint('api', __name__)

@api_bp.route('/chatbot', methods=['POST'])
def chatbot():
    data = request.get_json()
    user_message = data.get('message')
    
    # Get user context from session
    role = session.get('role')
    user_id = session.get('user_id')

    response = get_chatbot_response(user_message, role, user_id)

    return jsonify({
        'response': response
    })