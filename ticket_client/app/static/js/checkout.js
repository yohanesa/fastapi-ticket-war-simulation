const button=document.getElementById("finish");
const rejoinButton=document.getElementById("rejoin");
const result=document.getElementById("result");
rejoinButton.addEventListener("click",()=>location.assign("/"));
button.addEventListener("click",async()=>{
  button.disabled=true;
  try{
    const response=await fetch("/api/complete",{method:"POST"});
    if(response.ok){
      result.textContent="Checkout completed. Returning…";
      setTimeout(()=>location.assign("/"),1200);
    }else if(response.status===401||response.status===403){
      result.textContent="Admission timed out. Rejoin the waiting room to try again.";
      rejoinButton.hidden=false;
    }else{
      result.textContent="Could not complete checkout. Please try again.";
      button.disabled=false;
    }
  }catch{
    result.textContent="Could not reach the checkout service. Please try again.";
    button.disabled=false;
  }
});
