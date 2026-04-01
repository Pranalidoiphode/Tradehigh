###find max num
def find_max(nums):
    max_nums=nums[0]    ###compare 
    for num in nums:    
        if num>max_nums:
            max_nums=num
    return max_nums

print(find_max([4,5,10,2,5,5]))



### sorting by moving zero 
def move_zero(nums):
    result=[]

    for num in nums:
        if num !=0 :
            result.append(num)
    while len(result)<len(nums):
        result.append(0)
    return result
    
nums = [1,0,3,0,5]
print(move_zero(nums))


def freq_nums(nums):
    freq={}
    for num in nums:
        if num in freq:
            freq[num] +=1
        else:
            freq[num] =1
    return freq

nums=[1,2,2,3,3,3]
print(freq_nums(nums))



def char(vals):
    freq={}
    for val in vals:
        if val in freq:
            freq[val]+=1
        else:
            freq[val]=1
    return freq

vals='abbccdde'
print(char(vals))


