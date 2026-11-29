# Thoughts

## November 26, 2026

A current traveling over a wavy surface at the bottom has to develop a horizontal wave vector $\vec{k}_h$ that matches that surface. If we just think of a 2D case then this is equivalent to saying that if the distance between hills is $d$ then that has to correspond to a $2\pi$ revolution in the phase or that:

$$2\pi=k_hd\rightarrow k=2\pi/d$$

This, at least for our lee waves is the beginning of everything. 

Now if one is travelling within the wave, that means that the phase you see seems to be moving. Specifically, if the current you're in is moving at a pace of $U$ then after a time $t$ has elapsed that phase has moved:

$$k_h(\delta x)=k_h(Ut)$$

Which means that the wave appears to have a frequency of: 

$$\omega = -k_h U$$

The negative sign is there because as time passes it appears as if the land beneath you is rolling off behind you. 

These are internal waves and so we know that the dispersion relationship is given by:

$$\omega = -N \cos \theta$$

(same reason as above for the negative sign)

where:

$$N^2=-\frac{g}{\rho}\frac{d\rho}{dz}$$

is the Brunt–Väisälä frequency and represents the highest frequency an internal wave can have given the level of stratification in the medium. 

$\theta$ is the angle the wave vector $\{k_h, k_v\}$ makes with the horizontal. Restating this we then have:

$$\omega=-N \frac{k_h}{\sqrt{k_v^2+k_h^2}}=-k_h U$$

With some rearranging we arrive at the very simple relationship:

$$k_v^2+k_h^2=\frac{N^2}{U^2}$$

This simple relationship reveals a lot about the properties of lee waves because one has to remember that $k_h$ is _fixed_ by the bathymetry. No matter the current that $k_h$ remains the same. So as $U$ increases or decreases it actually changes both the magnitude of the wave vector along with angle of. The higher the $U$ the flatter the vector and the lower $\vec{k}$'s magnitude. Likewise if $N$ is higher in one place the magnitude of the vector increases and it rotates off to the left. 

Now a wave's energy, in general moves at the group velocity which is defined as:

$$\vec{c}_g=\nabla_{\vec{k}}\omega=\left\{ \frac{\partial \omega}{\partial k_h}, \frac{\partial \omega}{\partial k_v} \right\}$$

In our case this becomes:

$$\vec{c}_g=\frac{N}{\left(k_v^2 + k_h^2 \right)^{3/2}}\left\{ -k_v^2, k_vk_h \right\}$$

We can make our lives simpler in a moment here by noting that:

$$\frac{N}{\left(k_v^2 + k_h^2 \right)^{3/2}}=\frac{U}{k_v^2 + k_h^2}$$

from the relationship above. Therefore we have:

$$\vec{c}_g=\frac{U}{k_v^2 + k_h^2}\left\{ -k_v^2, k_vk_h \right\}$$

You'll note that the dot product of this and $\vec{k}$ is 0 so we know these are perpendicular as expected. 

However, when we return to the ground frame (instead of flowing along with the water) we have to add $U$ to this quantity giving us:

$$\vec{c}_{g,g}=U\left\{1 -\frac{k_v^2}{\kappa}, \frac{k_vk_h}{\kappa} \right\}$$

where $\kappa=k_v^2 + k_h^2$

This is the velocity in which energy travels from our lee wave. 

Let's do a little algebra with this to realize something pretty darn interesting. 

$$\kappa\vec{c}_{g,g}=U\left\{k_h^2, k_vk_h \right\}$$

$$\vec{k} \cdot \kappa\vec{c}_{g,g}=U(k_h k_h^2+k_vk_vk_h)=Uk_h(k_h^2+k_v^2)$$

$$|\kappa \vec{c}_{g,g}||\vec{k}|=U\sqrt{k_h^4+k_v^2k_h^2}\sqrt{k_h^2+k_v^2}=Uk_h\left(k_h^2+k_v^2\right)$$

So right away we see the direction of the group velocity in the ground frame is exactly the direction of $\vec{k}$. 

Furthermore we have that:

$$|\vec{c}_{g,g}|=\frac{U}{\kappa}\sqrt{k_h^4+k_v^2k_h^2}=\frac{Uk_h}{\sqrt{\kappa}}=\frac{U}{N}|\omega|$$

This gives us a few exceptionally simple, but intuitively powerful relationships:

>**Lee Wave Propogation**
>1. $k_h = 2\pi / d$
>2. $k_h^2 + k_v^2 = N^2/U^2$
>3. $|\omega| = k_h U < N \rightarrow U<N/k_h$ for wave formation to happen 
>4. Energy travels along the wave vector $\vec{k}$ with velocity $U|\omega|/N$ 

Now given the water cannot flow through the bottom, the water along the bottom has to move as $h/2 \cos(k_h x)$ where $h$ is the distance from the bottom of the rolling bathymetry to the top. Therefore if amplitude is half the height of the cycle we are driving water of a specific density through a gradient of $d\rho/dz$ a distance of $h/2$ in that half cycle. So the amplitude of our density change is $(h/2) (d\rho/dz)$.

That is to say, so long as we are in the linear regime, the height of the bottom tells you all you need to know about the amplitude of the waves. 

---

This tells me much about their creation. I now need similarly simple formulas for how things change as the medium changes. Then with those two in hand I can speak to breaking quite well. 

## November 27, 2026

So what happens as the wave moves and either $N$ or $U$ changes in the environment? 

Let's begin with $N$. The rule here is that the energy flux along the horizontal direction is conserved. Energy flux is given by:

$$c_{g,g,z}E$$

We have:

$$c_{g,g,z}=\frac{Uk_vk_h}{\kappa}=|\omega|\frac{k_v}{\kappa}$$

Note that because $U$ is not changing $\omega$ stays fixed. We can alter this a bit noting that:

$$|\omega|^2=N^2\frac{k_h^2}{k^2_v+k_h^2}\rightarrow k^2_v+k_h^2 =N^2k_h^2/|\omega|^2$$

to get:

$$c_{g,g,z}=|\omega|\frac{k_v}{\kappa}=\frac{|\omega|^3k_v}{N^2k_h^2}$$

The energy in our wave packet is given by:

$$\frac{1}{2}\rho N^2 \eta^2$$

where $\eta$ is the amplitude of the wave in question. So the thing that must remain constant is:

$$\frac{|\omega|^3k_v}{N^2k_h^2} \cdot \frac{1}{2}\rho N^2 \eta^2 \propto \eta^2k_v$$

Why does this matter?

It means that $\eta \propto 1/\sqrt{k_v}$ so when $N$ is the thing changing, as it change $k_v$ (which we'll see in a moment) we get a change in $\eta$ as well. Specifically as $N$ increases we'll see that $k_v$ increases making the waves shorter and shorter in the vertical direction (and therefore more unstable) but the $\eta$ will shrink (albeit more slowly) lending a bit of stability to the waves.  

So why does $k_v$ get larger as $N$ increases? Because this relationship must always hold:

$$k^2_v+k_h^2 =N^2k_h^2/|\omega|^2$$

So as $N$ goes up, because $k_h$ is fixed by the bottom and $\omega$ doesn't change, $k_h$ must go up!

Okay that sorts changes in $N$, what of changes in $U$? Once again:

$$k^2_v+k_h^2 =N^2k_h^2/|\omega|^2$$

so given $|\omega| = Uk$ we have:

$$k^2_v+k_h^2 =N^2k_h^2/|Uk_h|^2$$

so as $U$ drops $k_h$ increases and the waves get shorter and shorter in the horizontal direction. 

Now the energy relationship we care about here is that the "wave action flux" is conserved. That is we can't create or destroy packets (because only $U$ is changing):

$$F=\frac{c_{g,g,z}E}{|\omega|}=const.$$

That means that:

$$E = |\omega|F/c_{g,g,z}=|w|F\frac{N^2k_h^2}{|\omega|^3k_v}\propto \frac{1}{k_v|\omega|^2}$$

but we also know:

$$E=\frac{1}{2}\rho N^2 \eta^2\propto \frac{1}{k_v|\omega|^2}\rightarrow \eta \propto \frac{1}{\sqrt{k_v}(\omega)}$$

So here as $U$ shrinks there is some offset of stability due to $k_v$ growing but then that is decimated a drop in $\eta$ due to the change in frequency. Changes in $U$ are "stronger" than changes in $N$ at changing the steepness $k_v \eta$ of our waves. 

---

Learned a lot in the last few weeks so I think I'm ready to return to the salmon and see what we can learn. Couple of steps:

1. Determine the sticky vs non-sticky places
2. Pull some more layers (tides, sills, sediments(?), finer bathymetry)
3. Go to each sticky spot and see what's going on, go to the non-sticky spots and see what's going on

And we'll see what we find! But I really just want to build a map of coastal systems in Alaska starting from the most "interesting" spots for my research. 

Beyond this I was thinking about what to get into reading next and I think I've got it. I've got the big categories, now time to start to get to know the individuals. You don't understand the forest around you until you've become familiar with its denizens so I think the same applies here. Time to read little blurbs on all the various species that could come across a Chinook salmon. 







