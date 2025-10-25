

import requests
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class HubSpotClient:
    """
    HubSpot API Client for VectorShift integration.
    Handles authentication and common operations.
    """
    
    BASE_URL = "https://api.hubapi.com"
    
    def __init__(self, api_key: str):
        """
        Initialize HubSpot client with API key.
        
        Args:
            api_key: HubSpot API key (private app token)
        """
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def get_contact(self, contact_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a contact by ID.
        
        Args:
            contact_id: HubSpot contact ID
            
        Returns:
            Contact data or None if not found
        """
        try:
            url = f"{self.BASE_URL}/crm/v3/objects/contacts/{contact_id}"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching contact {contact_id}: {str(e)}")
            return None
    
    def create_contact(self, properties: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Create a new contact.
        
        Args:
            properties: Contact properties (email, firstname, lastname, etc.)
            
        Returns:
            Created contact data or None if failed
        """
        try:
            url = f"{self.BASE_URL}/crm/v3/objects/contacts"
            payload = {"properties": properties}
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating contact: {str(e)}")
            return None
    
    def update_contact(self, contact_id: str, properties: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Update an existing contact.
        
        Args:
            contact_id: HubSpot contact ID
            properties: Properties to update
            
        Returns:
            Updated contact data or None if failed
        """
        try:
            url = f"{self.BASE_URL}/crm/v3/objects/contacts/{contact_id}"
            payload = {"properties": properties}
            response = requests.patch(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error updating contact {contact_id}: {str(e)}")
            return None
    
    def search_contacts(self, filters: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Search for contacts using filters.
        
        Args:
            filters: Search filters
            
        Returns:
            Search results or None if failed
        """
        try:
            url = f"{self.BASE_URL}/crm/v3/objects/contacts/search"
            response = requests.post(url, headers=self.headers, json=filters)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error searching contacts: {str(e)}")
            return None
    
    def get_deal(self, deal_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a deal by ID.
        
        Args:
            deal_id: HubSpot deal ID
            
        Returns:
            Deal data or None if not found
        """
        try:
            url = f"{self.BASE_URL}/crm/v3/objects/deals/{deal_id}"
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching deal {deal_id}: {str(e)}")
            return None
    
    def create_deal(self, properties: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Create a new deal.
        
        Args:
            properties: Deal properties (dealname, amount, dealstage, etc.)
            
        Returns:
            Created deal data or None if failed
        """
        try:
            url = f"{self.BASE_URL}/crm/v3/objects/deals"
            payload = {"properties": properties}
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Error creating deal: {str(e)}")
            return None



def hubspot_action(action: str, api_key: str, **kwargs) -> Dict[str, Any]:
    """
    Execute a HubSpot action.
    
    Args:
        action: Action to perform (get_contact, create_contact, etc.)
        api_key: HubSpot API key
        **kwargs: Additional parameters for the action
        
    Returns:
        Result of the action
    """
    client = HubSpotClient(api_key)
    
    if action == "get_contact":
        contact_id = kwargs.get("contact_id")
        if not contact_id:
            return {"error": "contact_id is required"}
        return client.get_contact(contact_id) or {"error": "Contact not found"}
    
    elif action == "create_contact":
        properties = kwargs.get("properties", {})
        if not properties.get("email"):
            return {"error": "email is required"}
        return client.create_contact(properties) or {"error": "Failed to create contact"}
    
    elif action == "update_contact":
        contact_id = kwargs.get("contact_id")
        properties = kwargs.get("properties", {})
        if not contact_id:
            return {"error": "contact_id is required"}
        return client.update_contact(contact_id, properties) or {"error": "Failed to update contact"}
    
    elif action == "get_deal":
        deal_id = kwargs.get("deal_id")
        if not deal_id:
            return {"error": "deal_id is required"}
        return client.get_deal(deal_id) or {"error": "Deal not found"}
    
    elif action == "create_deal":
        properties = kwargs.get("properties", {})
        if not properties.get("dealname"):
            return {"error": "dealname is required"}
        return client.create_deal(properties) or {"error": "Failed to create deal"}
    
    else:
        return {"error": f"Unknown action: {action}"}