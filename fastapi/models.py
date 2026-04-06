from sqlalchemy import Column,Integer,String,Boolean,TIMESTAMP,DECIMAL,Enum
from sqlalchemy.sql.expression import text
from database import Base
import enum

class UserRole(enum.Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"


class Usertype(enum.Enum):
    income = "income"
    expense = "expense"



class createuser(Base):
    __tablename__= "create_user"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    phone = Column(String)
    email = Column(String, nullable=False, unique=True)
    password = Column(String,nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    isactive  = Column(Boolean,nullable=False,server_default='1')
    isdeleted = Column(Boolean,nullable=False,server_default='0')
    createdOn = Column(TIMESTAMP(timezone=True),nullable=False,server_default=text('CURRENT_TIMESTAMP'))


class financial_records(Base):
    __tablename__= "financial_records"
    id = Column(Integer, primary_key=True, index=True)
    created_by = Column(String)
    amount = Column(DECIMAL, nullable=True)
    type = Column(Enum(Usertype),nullable=False)
    category = Column(String) 
    date = Column(String)
    notes = Column(String)
    isactive  = Column(Boolean,nullable=False,server_default='1')
    isdeleted = Column(Boolean,nullable=False,server_default='0')
    createdOn = Column(TIMESTAMP(timezone=True),nullable=False,server_default=text('CURRENT_TIMESTAMP'))
   
    
   



