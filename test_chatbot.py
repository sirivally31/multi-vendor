from utils.chatbot import get_chatbot_response

print("Test 1 (Buyer):")
print(get_chatbot_response("I want to track my order #12345"))

print("\nTest 2 (Seller):")
print(get_chatbot_response("How do I see my recent sales payouts?"))

print("\nTest 3 (General):")
print(get_chatbot_response("What kind of laptops do you have?"))
